"""
Messagerie temps-réel — WebSocket + REST

Protocole WebSocket (ws://.../api/ws/messages?token=<jwt>)
─────────────────────────────────────────────────────────
Client → Serveur :
  { "type": "send",  "to": "<user_id>", "content": "texte" }
  { "type": "read",  "from": "<user_id>" }          ← marquer conv comme lue
  { "type": "ping" }

Serveur → Client :
  { "type": "message",  ...champs Message }
  { "type": "read_ack", "by": "<user_id>" }          ← l'autre a lu
  { "type": "online",   "user_id": "...", "online": true/false }
  { "type": "pong" }
  { "type": "error",    "detail": "..." }
"""

from __future__ import annotations

import json
import logging
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlmodel import or_, select
from sqlmodel.ext.asyncio.session import AsyncSession

from auth import decode_token, get_current_user_id
from database import get_session
from models import Message, User, generate_uuid, utc_now
from sanitize import sanitize_message

router = APIRouter(prefix="/messages", tags=["messages"])
logger = logging.getLogger(__name__)


# ── WebSocket Connection Manager ─────────────────────────────────────────────

class ConnectionManager:
    def __init__(self):
        # user_id → WebSocket
        self._connections: Dict[str, WebSocket] = {}

    async def connect(self, user_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._connections[user_id] = ws
        logger.info(f"[WS] connecté : {user_id} ({len(self._connections)} actifs)")
        # Notifier les autres que cet utilisateur est en ligne
        await self._broadcast_status(user_id, online=True, exclude=user_id)

    def disconnect(self, user_id: str) -> None:
        self._connections.pop(user_id, None)
        logger.info(f"[WS] déconnecté : {user_id} ({len(self._connections)} actifs)")

    def is_online(self, user_id: str) -> bool:
        return user_id in self._connections

    async def send(self, user_id: str, payload: dict) -> None:
        ws = self._connections.get(user_id)
        if ws:
            try:
                await ws.send_json(payload)
            except Exception as exc:
                logger.warning(f"[WS] send échoué pour {user_id}: {exc}")
                self.disconnect(user_id)

    async def _broadcast_status(self, user_id: str, online: bool, exclude: Optional[str] = None):
        payload = {"type": "online", "user_id": user_id, "online": online}
        for uid, ws in list(self._connections.items()):
            if uid == exclude:
                continue
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(uid)


manager = ConnectionManager()


# ── WebSocket endpoint ────────────────────────────────────────────────────────

@router.websocket("/ws")
async def websocket_messages(
    websocket: WebSocket,
    token: str = Query(...),
    db: AsyncSession = Depends(get_session),
):
    """Connexion WebSocket. Auth via ?token=<jwt>."""
    payload = decode_token(token)
    if not payload:
        await websocket.close(code=4001)
        return

    user_id: str = payload.get("sub")
    if not user_id:
        await websocket.close(code=4001)
        return

    await manager.connect(user_id, websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await manager.send(user_id, {"type": "error", "detail": "JSON invalide"})
                continue

            msg_type = data.get("type")

            # ── Ping ─────────────────────────────────────────────────────────
            if msg_type == "ping":
                await manager.send(user_id, {"type": "pong"})

            # ── Envoyer un message ────────────────────────────────────────────
            elif msg_type == "send":
                recipient_id      = data.get("to", "").strip()
                content           = sanitize_message(data.get("content", ""))
                related_entity_id = data.get("related_entity_id", "").strip() or None

                if not recipient_id or not content:
                    await manager.send(user_id, {"type": "error", "detail": "Champs manquants"})
                    continue

                # Vérifier que le destinataire existe
                recipient = await db.get(User, recipient_id)
                if not recipient:
                    await manager.send(user_id, {"type": "error", "detail": "Destinataire introuvable"})
                    continue

                # Persister
                msg = Message(
                    id=generate_uuid(),
                    sender_id=user_id,
                    recipient_id=recipient_id,
                    content=content,
                    related_entity_id=related_entity_id,
                    is_read=False,
                    created_at=utc_now(),
                )
                db.add(msg)
                await db.commit()
                await db.refresh(msg)

                serialized = _serialize(msg)

                # Envoyer aux deux parties
                await manager.send(user_id, serialized)
                await manager.send(recipient_id, serialized)

            # ── Marquer comme lu ──────────────────────────────────────────────
            elif msg_type == "read":
                other_id = data.get("from", "").strip()
                if not other_id:
                    continue

                # Marquer tous les messages non-lus de other_id → user_id
                result = await db.exec(
                    select(Message).where(
                        Message.sender_id == other_id,
                        Message.recipient_id == user_id,
                        Message.is_read == False,
                    )
                )
                unread = result.all()
                for m in unread:
                    m.is_read = True
                    db.add(m)
                if unread:
                    await db.commit()

                # Notifier l'expéditeur que ses messages ont été lus
                await manager.send(other_id, {"type": "read_ack", "by": user_id})

            else:
                await manager.send(user_id, {"type": "error", "detail": f"Type inconnu: {msg_type}"})

    except WebSocketDisconnect:
        manager.disconnect(user_id)
        await manager._broadcast_status(user_id, online=False)


# ── REST endpoints ────────────────────────────────────────────────────────────

@router.get("/conversations")
async def get_conversations(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Retourne la liste des conversations avec le dernier message et le nb de non-lus."""
    # Tous les messages impliquant cet utilisateur
    result = await db.exec(
        select(Message).where(
            or_(Message.sender_id == user_id, Message.recipient_id == user_id)
        ).order_by(Message.created_at.desc())
    )
    all_messages: List[Message] = result.all()

    # Regrouper par "autre utilisateur"
    conv_map: Dict[str, dict] = {}
    for m in all_messages:
        other_id = m.recipient_id if m.sender_id == user_id else m.sender_id
        if other_id not in conv_map:
            conv_map[other_id] = {
                "last_message": m,
                "unread_count": 0,
            }
        # Compter non-lus (messages reçus non lus)
        if m.recipient_id == user_id and not m.is_read:
            conv_map[other_id]["unread_count"] += 1

    if not conv_map:
        return []

    # Charger les profils des interlocuteurs
    conversations = []
    for other_id, data in conv_map.items():
        other_user = await db.get(User, other_id)
        if not other_user:
            continue
        lm = data["last_message"]
        conversations.append({
            "user": {
                "id": other_user.id,
                "first_name": other_user.first_name,
                "last_name": other_user.last_name,
                "avatar_url": other_user.avatar_url,
            },
            "last_message": {
                "id": lm.id,
                "content": lm.content,
                "sender_id": lm.sender_id,
                "created_at": lm.created_at.isoformat(),
                "is_read": lm.is_read,
            },
            "unread_count": data["unread_count"],
            "online": manager.is_online(other_id),
        })

    return conversations


@router.get("/history/{other_user_id}")
async def get_history(
    other_user_id: str,
    limit: int = 50,
    before: Optional[str] = None,   # ISO datetime — charger les messages AVANT cette date (pagination)
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Historique des messages entre deux utilisateurs.
    Paramètres :
    - limit : nombre de messages (défaut 50)
    - before : ISO datetime — retourne les messages antérieurs à cette date (scroll vers le haut)
    """
    from datetime import datetime
    stmt = select(Message).where(
        or_(
            (Message.sender_id == user_id) & (Message.recipient_id == other_user_id),
            (Message.sender_id == other_user_id) & (Message.recipient_id == user_id),
        )
    )
    if before:
        try:
            before_dt = datetime.fromisoformat(before.replace("Z", "+00:00"))
            stmt = stmt.where(Message.created_at < before_dt)
        except ValueError:
            pass

    stmt = stmt.order_by(Message.created_at.desc()).limit(limit)
    result = await db.exec(stmt)
    messages = result.all()
    # Retourner en ordre chronologique (ASC)
    return [_serialize(m) for m in reversed(messages)]


@router.post("/send/{recipient_id}")
async def send_message_rest(
    recipient_id: str,
    body: dict,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Fallback REST pour envoyer un message (si WebSocket indisponible)."""
    content = sanitize_message(body.get("content") or "")
    if not content:
        raise HTTPException(status_code=400, detail="Contenu vide")

    recipient = await db.get(User, recipient_id)
    if not recipient:
        raise HTTPException(status_code=404, detail="Destinataire introuvable")

    msg = Message(
        id=generate_uuid(),
        sender_id=user_id,
        recipient_id=recipient_id,
        content=content,
        is_read=False,
        created_at=utc_now(),
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    serialized = _serialize(msg)
    # Pousser en temps réel si le destinataire est connecté
    await manager.send(recipient_id, serialized)
    return serialized


@router.get("/online/{other_user_id}")
async def check_online(
    other_user_id: str,
    _: str = Depends(get_current_user_id),
):
    return {"user_id": other_user_id, "online": manager.is_online(other_user_id)}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _serialize(msg: Message) -> dict:
    return {
        "type": "message",
        "id": msg.id,
        "sender_id": msg.sender_id,
        "recipient_id": msg.recipient_id,
        "content": msg.content,
        "related_entity_id": msg.related_entity_id,
        "is_read": msg.is_read,
        "created_at": msg.created_at.isoformat(),
    }
