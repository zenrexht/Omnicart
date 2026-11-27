
import os
from string import Template

# URL de l'application frontend — configurable via variable d'environnement
APP_URL = os.getenv("APP_URL", "http://localhost:3000")

# Template email de base (en-tête, pied de page)
BASE_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
        .container { max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 8px; background-color: #ffffff; }
        .header { background-color: #2563eb; color: white; padding: 20px; text-align: center; border-radius: 8px 8px 0 0; }
        .content { padding: 30px 20px; }
        .footer { text-align: center; font-size: 12px; color: #666; padding-top: 20px; border-top: 1px solid #eee; margin-top: 20px; }
        .btn { display: inline-block; background-color: #2563eb; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; margin-top: 20px; }
        .details { background-color: #f8fafc; padding: 15px; border-radius: 4px; margin: 15px 0; border-left: 4px solid #2563eb; }
        .warning { color: #dc2626; font-weight: bold; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>OmniCart</h2>
        </div>
        <div class="content">
            $content
        </div>
        <div class="footer">
            <p>&copy; 2025 OmniCart. Tous droits réservés.</p>
            <p>Besoin d'aide ? <a href="mailto:support@omnicart.ht">Contactez-nous</a></p>
        </div>
    </div>
</body>
</html>
"""

# Template Confirmation Réservation (Client)
BOOKING_CONFIRMATION_CONTENT = """
<h3>Bonjour $customer_name,</h3>
<p>Votre réservation a été confirmée avec succès !</p>

<div class="details">
    <p><strong>Commande :</strong> #$order_number</p>
    <p><strong>Service :</strong> $service_name</p>
    <p><strong>Date :</strong> $booking_date</p>
    <p><strong>Heure :</strong> $booking_time</p>
    <p><strong>Lieu :</strong> $address</p>
    <p><strong>Prix Total :</strong> $total_price HTG</p>
</div>

<p>L'artisan a été notifié de votre réservation.</p>
<p>Vous pouvez consulter les détails de votre commande à tout moment sur votre <a href="$app_link/mes-commandes">espace client</a>.</p>

<a href="$app_link/mes-commandes" class="btn">Voir ma commande</a>
"""

# Template Notification Artisan (Nouvelle réservation)
ARTISAN_NOTIFICATION_CONTENT = """
<h3>Bonjour $artisan_name,</h3>
<p>Vous avez reçu une nouvelle réservation !</p>

<div class="details">
    <p><strong>Client :</strong> $customer_name</p>
    <p><strong>Service :</strong> $service_name</p>
    <p><strong>Date :</strong> $booking_date</p>
    <p><strong>Heure :</strong> $booking_time</p>
    <p><strong>Lieu :</strong> $address</p>
    <p><strong>Montant à percevoir :</strong> $payout_amount HTG</p>
</div>

<p>Merci de vous préparer pour ce rendez-vous.</p>

<a href="$app_link/artisan/dashboard" class="btn">Gérer mes réservations</a>
"""

# Template Annulation (Client -> Artisan & Client)
CANCELLATION_NOTIFICATION_CONTENT = """
<h3>Bonjour $recipient_name,</h3>
<p>La commande #$order_number concernant le service <strong>$service_name</strong> a été annulée.</p>

<div class="details">
    <p><strong>Date prévue :</strong> $booking_date à $booking_time</p>
    <p><strong>Raison :</strong> Annulation client</p>
</div>

<p>Si un remboursement est applicable, il a été traité conformément à nos conditions générales.</p>
"""

STORE_SUSPENDED_CONTENT = """
<h3>Bonjour $owner_name,</h3>
<p>Nous vous informons que votre boutique <strong>$store_name</strong> a été <span class="warning">suspendue</span>.</p>

<div class="details">
    <p><strong>Raison :</strong> $reason</p>
</div>

<p>Si vous pensez qu'il s'agit d'une erreur ou souhaitez contester cette décision, veuillez contacter notre équipe de support.</p>

<a href="mailto:support@omnicart.ht" class="btn">Contacter le support</a>
"""

STORE_PAYMENT_SUCCESS_CONTENT = """
<h3>Bonjour $owner_name,</h3>
<p>Votre paiement d'activation pour la boutique <strong>$store_name</strong> a été reçu avec succès !</p>

<div class="details">
    <p><strong>Boutique :</strong> $store_name</p>
    <p><strong>Montant payé :</strong> $amount HTG</p>
    <p><strong>ID de transaction MonCash :</strong> <code>$transaction_id</code></p>
    <p><strong>Statut :</strong> En attente de validation par notre équipe</p>
</div>

<p>Notre équipe examinera votre boutique dans les plus brefs délais. Vous recevrez une notification dès que votre boutique sera approuvée.</p>
<p>Conservez cet identifiant de transaction comme preuve de paiement.</p>

<a href="$frontend_url/mes-boutiques" class="btn">Voir mes boutiques</a>
"""

class EmailTemplates:
    @staticmethod
    def get_booking_confirmation(customer_name, order_number, service_name, booking_date, booking_time, address, total_price):
        content = Template(BOOKING_CONFIRMATION_CONTENT).safe_substitute(
            customer_name=customer_name,
            order_number=order_number,
            service_name=service_name,
            booking_date=booking_date,
            booking_time=booking_time,
            address=address,
            total_price=total_price,
            app_link=APP_URL
        )
        return Template(BASE_TEMPLATE).safe_substitute(content=content)

    @staticmethod
    def get_artisan_notification(artisan_name, customer_name, service_name, booking_date, booking_time, address, payout_amount):
        content = Template(ARTISAN_NOTIFICATION_CONTENT).safe_substitute(
            artisan_name=artisan_name,
            customer_name=customer_name,
            service_name=service_name,
            booking_date=booking_date,
            booking_time=booking_time,
            address=address,
            payout_amount=payout_amount,
            app_link=APP_URL
        )
        return Template(BASE_TEMPLATE).safe_substitute(content=content)

    @staticmethod
    def get_cancellation_notification(recipient_name, order_number, service_name, booking_date, booking_time):
        content = Template(CANCELLATION_NOTIFICATION_CONTENT).safe_substitute(
            recipient_name=recipient_name,
            order_number=order_number,
            service_name=service_name,
            booking_date=booking_date,
            booking_time=booking_time
        )
        return Template(BASE_TEMPLATE).safe_substitute(content=content)

    @staticmethod
    def get_store_suspended(owner_name, store_name, reason):
        content = Template(STORE_SUSPENDED_CONTENT).safe_substitute(
            owner_name=owner_name,
            store_name=store_name,
            reason=reason
        )
        return Template(BASE_TEMPLATE).safe_substitute(content=content)

    @staticmethod
    def get_store_payment_success(owner_name, store_name, amount, transaction_id, frontend_url):
        content = Template(STORE_PAYMENT_SUCCESS_CONTENT).safe_substitute(
            owner_name=owner_name,
            store_name=store_name,
            amount=amount,
            transaction_id=transaction_id,
            frontend_url=frontend_url,
        )
        return Template(BASE_TEMPLATE).safe_substitute(content=content)
