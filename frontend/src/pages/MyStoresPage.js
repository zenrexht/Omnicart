import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import { useAuth } from "../context/AuthContext";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Textarea } from "../components/ui/textarea";
import { Card, CardContent } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "../components/ui/tooltip";
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
    DialogTrigger,
} from "../components/ui/dialog";
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "../components/ui/select";
import { toast } from "sonner";
import {
    Plus,
    Store,
    CheckCircle,
    MapPin,
    FileText,
    CreditCard,
    Clock,
    XCircle,
    AlertTriangle,
    Loader2,
    ShieldCheck,
    Upload,
    PenLine,
    UserCheck,
} from "lucide-react";
import axios from "axios";
import AddressFormGroup from "../components/AddressFormGroup";

const API_URL = (process.env.REACT_APP_BACKEND_URL || "") + "/api";

export default function MyStoresPage() {
    const { hasRole, activateRole } = useAuth();
    const navigate = useNavigate();
    const handlePay = (storeId) => {
        navigate(`/store-payment/${storeId}`);
    };


    const [stores, setStores] = useState([]);
    const [categories, setCategories] = useState([]);
    const [loading, setLoading] = useState(true);
    const [subscriptions, setSubscriptions] = useState({});

    // Wizard State
    const [dialogOpen, setDialogOpen] = useState(false);
    const [creating, setCreating] = useState(false);
    const [step, setStep] = useState(1);
    const [completedSteps, setCompletedSteps] = useState(new Set());

    // KYC State (Step 2)
    const [kycData, setKycData] = useState({
        id_document_url: null,
        selfie_url: null,
        proof_of_address_url: null,
    });
    const [kycSubmitting, setKycSubmitting] = useState(false);
    const [kycSubmitted, setKycSubmitted] = useState(false);

    // Contract State (Step 3)
    const [contractTerms, setContractTerms] = useState(null);
    const [contractSignature, setContractSignature] = useState("");
    const [contractSigning, setContractSigning] = useState(false);
    const [contractSigned, setContractSigned] = useState(false);

    const [formData, setFormData] = useState({
        name: "",
        store_type: "SELLER", // Updated default to Uppercase to match Enum
        description: "",
        address: "",
        city: "",
        region: "",
        zipCode: "",
        countryCode: "ht",
        address_details: "",
        phone: "",
        facebook_url: "",
        selected_categories: [], // Multi-select
        lat: null,
        lng: null,
        legal_docs: null,
        legal_docs_url: null,
        // Delivery configuration (Step 4)
        delivery_type: "paid_store", // paid_store, paid_third_party, free_store, free_third_party
        free_delivery_radius: 5, // km
        base_price: 100, // HTG
        price_per_lb: 20, // HTG/lb
        price_per_km: 5, // HTG/km
        // Artisan service configuration (Step 4 - artisan only)
        working_hours_start: "09:00",
        working_hours_end: "17:00",
        service_zone_radius: 10, // km
        service_location_type: "both", // home, shop, both
        parallel_slots: 1 // number of simultaneous appointments
    });

    useEffect(() => {
        fetchStores();
        fetchCategories();
    }, []);

    const fetchStores = async () => {
        try {
            const response = await axios.get(`${API_URL}/stores/my-stores`);
            const storeList = response.data;
            setStores(storeList);

            // Charger le statut d'abonnement pour chaque boutique active
            const subMap = {};
            await Promise.all(
                storeList
                    .filter(s => s.status === 'ACTIVE')
                    .map(async s => {
                        try {
                            const res = await axios.get(`${API_URL}/subscriptions/my-store/${s.id}`);
                            subMap[s.id] = res.data;
                        } catch (_) {}
                    })
            );
            setSubscriptions(subMap);
        } catch (error) {
            console.error("Error fetching stores:", error);
        } finally {
            setLoading(false);
        }
    };

    const fetchCategories = async () => {
        try {
            const res = await axios.get(`${API_URL}/categories`);
            setCategories(res.data);
        } catch (e) { }
    };

    // Helper function for status badges
    const getStatusBadge = (store) => {
        const statusConfig = {
            'DRAFT': {
                color: 'bg-gray-100 text-gray-700 border-gray-300',
                text: 'Brouillon',
                icon: FileText
            },
            'PENDING_KYC': {
                color: 'bg-purple-100 text-purple-800 border-purple-300',
                text: 'Vérification identité en cours',
                icon: UserCheck
            },
            'REJECTED_KYC': {
                color: 'bg-red-100 text-red-800 border-red-300',
                text: 'Identité rejetée — à renouveler',
                icon: XCircle
            },
            'PENDING_APPROVAL': {
                color: 'bg-yellow-100 text-yellow-800 border-yellow-300',
                text: 'En attente validation',
                icon: Clock
            },
            'ACTIVE': {
                color: 'bg-green-100 text-green-800 border-green-300',
                text: 'Active',
                icon: CheckCircle
            },
            'REJECTED': {
                color: 'bg-red-100 text-red-800 border-red-300',
                text: 'Rejetée',
                icon: XCircle
            },
            'VACATION': {
                color: 'bg-blue-100 text-blue-800 border-blue-300',
                text: 'Mode Vacances',
                icon: Clock
            },
            'SUSPENDED': {
                color: 'bg-red-100 text-red-800 border-red-300',
                text: 'Suspendue (Admin)',
                icon: AlertTriangle
            }
        };

        const config = statusConfig[store.status] || statusConfig['DRAFT'];
        const Icon = config.icon;

        return (
            <Badge variant="outline" className={`gap-1.5 ${config.color} border`}>
                <Icon className="h-3.5 w-3.5" />
                {config.text}
            </Badge>
        );
    };

    // --- Wizard Logic ---

    // Helper for conditional dashboard navigation
    const navigateToDashboard = (store) => {
        const path = store.store_type === 'ARTISAN'
            ? `/artisan-dashboard/${store.id}`
            : `/seller-dashboard/${store.id}`;
        navigate(path);
    };

    const handleNext = () => setStep(step + 1);
    const handleBack = () => setStep(step - 1);

    const toggleCategory = (catId) => {
        const current = formData.selected_categories;
        if (current.includes(catId)) {
            setFormData({ ...formData, selected_categories: current.filter(id => id !== catId) });
        } else {
            setFormData({ ...formData, selected_categories: [...current, catId] });
        }
    };

    const handleCreateStore = async () => {
        setCreating(true);
        try {
            const social_links = formData.facebook_url ? { facebook: formData.facebook_url } : null;

            // Prepare service_config for artisan stores
            const service_config = formData.store_type === 'ARTISAN' ? {
                working_hours: {
                    start: formData.working_hours_start,
                    end: formData.working_hours_end
                },
                service_zone_radius: formData.service_zone_radius,
                service_location_type: formData.service_location_type,
                parallel_slots: formData.parallel_slots
            } : null;

            // Derive store_category
            let store_category = "PRODUCT";
            if (formData.store_type === "ARTISAN") {
                store_category = "SERVICE";
            }
            // Generate slug
            const slug = formData.name.toLowerCase().replace(/ /g, '-').replace(/[^\w-]+/g, '');

            const storeData = {
                name: formData.name,
                slug: slug, // Added slug
                store_type: formData.store_type,
                store_category: store_category, // Added store_category
                description: formData.description,
                address: formData.address,
                city: formData.city,
                region: formData.region,
                zip_code: formData.zipCode,
                country_code: formData.countryCode,
                address_details: formData.address_details,
                phone: formData.phone,
                social_links,
                proposed_categories: formData.selected_categories,
                coordinates: (formData.lat && formData.lng) ? { lat: formData.lat, lng: formData.lng } : null,
                legal_docs_url: formData.legal_docs_url || null,
                service_config // Add service config for artisans
            };

            const response = await axios.post(`${API_URL}/stores`, storeData);
            toast.success("Boutique créée ! En attente de vérification d'identité.");
            setDialogOpen(false);
            resetForm();
            fetchStores();

        } catch (error) {
            // FIX: Ensure message is a string, not an object
            let message = "Erreur lors de la création";
            if (error.response?.data?.detail) {
                const detail = error.response.data.detail;
                message = typeof detail === 'string' ? detail : JSON.stringify(detail);
            } else if (error.message) {
                message = error.message;
            }

            console.error("Create Store Error:", error);
            toast.error(message);
            setCreating(false);
        }
    };

    const resetForm = () => {
        setStep(1);
        setCompletedSteps(new Set());
        setFormData({
            name: "",
            store_type: "SELLER",
            description: "",
            address: "",
            city: "",
            region: "",
            zipCode: "",
            countryCode: "ht",
            address_details: "",
            phone: "",
            facebook_url: "",
            selected_categories: [],
            lat: null,
            lng: null,
            legal_docs: null,
            legal_docs_url: null,
        });
        setKycData({ id_document_url: null, selfie_url: null, proof_of_address_url: null });
        setKycSubmitted(false);
        setContractSignature("");
        setContractSigned(false);
        setContractTerms(null);
        setCreating(false);
    };

    // ── Handlers KYC ──────────────────────────────────────────────────────────

    const uploadKycFile = async (file, field) => {
        if (!file) return;
        if (file.size > 5 * 1024 * 1024) { toast.error("Fichier trop volumineux (> 5 MB)"); return; }
        const fd = new FormData();
        fd.append("file", file);
        try {
            const res = await axios.post(`${API_URL}/uploads?folder=kyc`, fd);
            setKycData(prev => ({ ...prev, [field]: res.data.url }));
            toast.success("Document téléchargé !");
        } catch {
            toast.error("Erreur lors de l'envoi du document");
        }
    };

    const handleKycSubmit = async () => {
        if (!kycData.id_document_url || !kycData.selfie_url || !kycData.proof_of_address_url) {
            return toast.error("Les 3 documents sont obligatoires.");
        }
        setKycSubmitting(true);
        try {
            await axios.post(`${API_URL}/kyc/submit`, kycData);
            setKycSubmitted(true);
            toast.success("Documents soumis ! Vous pouvez continuer pendant la vérification.");
            setCompletedSteps(prev => new Set([...prev, 2]));
            setStep(3);
            // Charger les termes du contrat
            const termsRes = await axios.get(`${API_URL}/contract/terms`);
            setContractTerms(termsRes.data);
        } catch (err) {
            toast.error(err.response?.data?.detail || "Erreur lors de la soumission KYC");
        } finally {
            setKycSubmitting(false);
        }
    };

    // ── Handler Contrat ───────────────────────────────────────────────────────

    const handleContractSign = async () => {
        if (!contractSignature || contractSignature.trim().length < 2) {
            return toast.error("Veuillez saisir votre nom complet pour signer.");
        }
        setContractSigning(true);
        try {
            await axios.post(`${API_URL}/contract/sign`, { full_name_signature: contractSignature.trim() });
            setContractSigned(true);
            toast.success("Contrat signé avec succès !");
            setCompletedSteps(prev => new Set([...prev, 3]));
            setStep(4);
        } catch (err) {
            toast.error(err.response?.data?.detail || "Erreur lors de la signature");
        } finally {
            setContractSigning(false);
        }
    };

    // --- Render Steps (PRD : Bienvenue → Identité → Contrat → Boutique) ---

    const WIZARD_STEPS = [
        { label: "Bienvenue", icon: Store },
        { label: "Identité", icon: ShieldCheck },
        { label: "Contrat", icon: PenLine },
        { label: "Boutique", icon: MapPin },
    ];

    const renderStepper = () => (
        <div className="flex items-center justify-between mb-2">
            {WIZARD_STEPS.map((s, i) => {
                const idx = i + 1;
                const active = idx === step;
                const done = completedSteps.has(idx);
                const lineCompleted = completedSteps.has(idx) && completedSteps.has(idx + 1);
                return (
                    <div key={i} className="flex items-center flex-1">
                        <div className="flex flex-col items-center flex-1">
                            <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold border-2 transition-colors
                                ${done ? "bg-green-500 border-green-500 text-white" : active ? "bg-orange-500 border-orange-500 text-white" : "bg-gray-100 border-gray-300 text-gray-400"}`}>
                                {done ? <CheckCircle className="h-4 w-4" /> : idx}
                            </div>
                            <span className={`text-xs mt-1 font-medium ${active ? "text-orange-600" : done ? "text-green-600" : "text-gray-400"}`}>{s.label}</span>
                        </div>
                        {idx < WIZARD_STEPS.length && (
                            <div className={`h-0.5 flex-1 mx-1 ${lineCompleted ? "bg-green-400" : "bg-gray-200"}`} />
                        )}
                    </div>
                );
            })}
        </div>
    );

    // Étape 1 — Bienvenue
    const renderWelcome = () => (
        <div className="space-y-6 py-2">
            <div className="text-center">
                <div className="w-16 h-16 bg-orange-100 rounded-full flex items-center justify-center mx-auto mb-4">
                    <Store className="h-8 w-8 text-orange-500" />
                </div>
                <h3 className="text-xl font-bold">Bienvenue, futur·e vendeur·se OmniCart</h3>
                <p className="text-sm text-muted-foreground mt-2">
                    Avant d'ouvrir votre boutique, trois étapes courtes nous permettent de vérifier votre identité et de sécuriser votre relation avec OmniCart.
                </p>
            </div>
            <div className="space-y-3">
                {[
                    { icon: ShieldCheck, label: "Vérification d'identité", desc: "Pièce d'identité, selfie et justificatif d'adresse" },
                    { icon: PenLine, label: "Signature du contrat vendeur", desc: "Conditions, commissions et frais d'abonnement" },
                    { icon: MapPin, label: "Configuration de la boutique", desc: "Nom, description, catégories et localisation" },
                ].map(({ icon: Icon, label, desc }) => (
                    <div key={label} className="flex items-start gap-3 p-3 rounded-lg border bg-gray-50">
                        <Icon className="h-5 w-5 text-orange-500 mt-0.5 shrink-0" />
                        <div>
                            <p className="font-medium text-sm">{label}</p>
                            <p className="text-xs text-muted-foreground">{desc}</p>
                        </div>
                    </div>
                ))}
            </div>
            <p className="text-xs text-muted-foreground text-center">
                Vous pourrez commencer à préparer votre catalogue pendant la vérification de votre identité. La vente en gros et la revente se paramètrent après l'ouverture de la boutique.
            </p>
        </div>
    );

    // Étape 2 — KYC
    const renderKYC = () => (
        <div className="space-y-5">
            <div className="p-3 bg-blue-50 border border-blue-100 rounded-lg text-sm text-blue-700">
                <strong>Pourquoi ces documents ?</strong> OmniCart vérifie l'identité de chaque vendeur pour protéger les acheteurs et respecter la Politique de confidentialité. La vérification est effectuée manuellement par notre équipe — vos documents ne sont jamais partagés avec des tiers.
            </div>

            {[
                { field: "id_document_url", label: "Pièce d'identité (recto/verso)", desc: "CIN, passeport ou permis de conduire", accept: "image/*,.pdf" },
                { field: "selfie_url", label: "Selfie", desc: "Photo prise à l'instant (pas d'upload depuis la galerie recommandé)", accept: "image/*" },
                { field: "proof_of_address_url", label: "Justificatif d'adresse", desc: "Facture, attestation ou tout document officiel récent", accept: "image/*,.pdf" },
            ].map(({ field, label, desc, accept }) => (
                <div key={field} className="space-y-1">
                    <Label className="text-sm font-medium">{label} <span className="text-red-500">*</span></Label>
                    <p className="text-xs text-muted-foreground">{desc}</p>
                    <div className={`border-2 border-dashed rounded-lg p-3 text-center transition-colors ${kycData[field] ? "border-green-400 bg-green-50" : "border-gray-300 hover:border-orange-300"}`}>
                        {kycData[field] ? (
                            <p className="text-sm text-green-600 flex items-center justify-center gap-2">
                                <CheckCircle className="h-4 w-4" /> Document reçu
                                <button className="text-xs text-gray-400 hover:text-red-500 ml-2" onClick={() => setKycData(p => ({ ...p, [field]: null }))}>Modifier</button>
                            </p>
                        ) : (
                            <label className="cursor-pointer">
                                <Upload className="h-5 w-5 text-gray-400 mx-auto mb-1" />
                                <span className="text-xs text-muted-foreground">Cliquer pour télécharger</span>
                                <input type="file" accept={accept} className="hidden" onChange={(e) => uploadKycFile(e.target.files[0], field)} />
                            </label>
                        )}
                    </div>
                </div>
            ))}

            <Button
                className="w-full"
                onClick={handleKycSubmit}
                disabled={kycSubmitting || !kycData.id_document_url || !kycData.selfie_url || !kycData.proof_of_address_url}
            >
                {kycSubmitting ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Envoi en cours...</> : "Soumettre mes documents et continuer"}
            </Button>
            <div className="relative flex items-center gap-2 my-1">
                <div className="flex-1 h-px bg-gray-200" />
                <span className="text-xs text-gray-400">ou</span>
                <div className="flex-1 h-px bg-gray-200" />
            </div>
            <Button variant="outline" className="w-full text-sm" onClick={() => setStep(4)}>
                Paramétrer ma boutique d'abord — je ferai le KYC plus tard
            </Button>
            <p className="text-xs text-muted-foreground text-center">
                Votre boutique restera en brouillon jusqu'à la vérification de votre identité.
            </p>
        </div>
    );

    // Étape 3 — Signature Contrat
    const renderContract = () => (
        <div className="space-y-5">
            <div className="space-y-3 p-4 border rounded-lg bg-gray-50 max-h-56 overflow-y-auto text-sm">
                <h4 className="font-semibold text-base">Contrat Vendeur/Artisan OmniCart</h4>
                {contractTerms ? (
                    <>
                        <div className="p-3 bg-orange-50 border border-orange-200 rounded font-medium text-sm space-y-1">
                            <p>Commission OmniCart : <strong>{contractTerms.commission_rate_percent} %</strong> sur chaque vente</p>
                            <p>Frais d'abonnement annuel : <strong>{contractTerms.subscription_fee_htg.toLocaleString()} HTG</strong></p>
                            <p>Palier gratuit : <strong>{contractTerms.subscription_free_products} produit</strong> sans abonnement</p>
                        </div>
                        <p className="text-xs text-muted-foreground">
                            En signant ce contrat, vous acceptez les conditions de vente, les taux de commission et les frais d'abonnement en vigueur (version {contractTerms.contract_version}). La politique des produits interdits s'applique à tous vos articles.
                        </p>
                    </>
                ) : (
                    <p className="text-muted-foreground text-xs">Chargement des termes...</p>
                )}
                <div className="text-xs text-muted-foreground space-y-1">
                    <p>• <a href="/legal/contrat-vendeur" target="_blank" className="text-orange-500 hover:underline">Contrat Vendeur/Artisan complet</a></p>
                    <p>• <a href="/legal/commissions" target="_blank" className="text-orange-500 hover:underline">Annexe Commissions</a></p>
                    <p>• <a href="/legal/frais-boutique" target="_blank" className="text-orange-500 hover:underline">Annexe Frais Boutique</a></p>
                    <p>• <a href="/legal/produits-interdits" target="_blank" className="text-orange-500 hover:underline">Politique Produits Interdits</a></p>
                </div>
            </div>

            <div className="space-y-2">
                <Label htmlFor="contract-name">Saisissez votre nom complet pour signer <span className="text-red-500">*</span></Label>
                <p className="text-xs text-muted-foreground">Cette saisie vaut signature électronique et sera enregistrée avec votre adresse IP.</p>
                <Input
                    id="contract-name"
                    placeholder="Jean Dupont"
                    value={contractSignature}
                    onChange={(e) => setContractSignature(e.target.value)}
                    disabled={contractSigned}
                />
            </div>

            {!contractSigned ? (
                <>
                    <Button className="w-full" onClick={handleContractSign} disabled={contractSigning || contractSignature.trim().length < 2}>
                        {contractSigning ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Signature...</> : "Signer le contrat et continuer"}
                    </Button>
                    <div className="relative flex items-center gap-2 my-1">
                        <div className="flex-1 h-px bg-gray-200" />
                        <span className="text-xs text-gray-400">ou</span>
                        <div className="flex-1 h-px bg-gray-200" />
                    </div>
                    <Button variant="outline" className="w-full text-sm" onClick={() => setStep(4)}>
                        Paramétrer ma boutique d'abord — je signerai plus tard
                    </Button>
                    <p className="text-xs text-muted-foreground text-center">
                        La signature du contrat sera requise avant la publication de vos produits.
                    </p>
                </>
            ) : (
                <div className="flex items-center gap-2 text-green-600 text-sm">
                    <CheckCircle className="h-4 w-4" /> Contrat signé — vous pouvez configurer votre boutique.
                </div>
            )}
        </div>
    );

    // Étape 4 — Infos boutique (formulaire consolidé)
    const renderStoreInfo = () => (
        <div className="space-y-4">
            {/* Nom & Type */}
            <div className="space-y-2">
                <Label>Nom de la boutique <span className="text-red-500">*</span></Label>
                <Input value={formData.name} onChange={(e) => setFormData({ ...formData, name: e.target.value })} placeholder="Ma Boutique" />
            </div>
            <div className="space-y-2">
                <Label>Type</Label>
                <Select value={formData.store_type} onValueChange={(v) => setFormData({ ...formData, store_type: v })}>
                    <SelectTrigger><SelectValue /></SelectTrigger>
                    <SelectContent>
                        <SelectItem value="SELLER">Vendeur</SelectItem>
                        <SelectItem value="SUPPLIER">Fournisseur</SelectItem>
                        <SelectItem value="ARTISAN">Artisan</SelectItem>
                    </SelectContent>
                </Select>
            </div>
            <div className="space-y-2">
                <Label>Description</Label>
                <Textarea value={formData.description} onChange={(e) => setFormData({ ...formData, description: e.target.value })} rows={3} />
            </div>
            {/* Catégories */}
            <div className="space-y-2">
                <Label>Catégories</Label>
                <div className="grid grid-cols-2 gap-2 max-h-36 overflow-y-auto border p-2 rounded">
                    {categories.map(cat => (
                        <div key={cat.id} className="flex items-center space-x-2">
                            <input type="checkbox" id={cat.id} checked={formData.selected_categories.includes(cat.id)} onChange={() => toggleCategory(cat.id)} className="rounded border-gray-300 accent-orange-500" />
                            <label htmlFor={cat.id} className="text-sm cursor-pointer select-none">{cat.name}</label>
                        </div>
                    ))}
                </div>
            </div>
            {/* Localisation */}
            <div className="space-y-2">
                <Label>Localisation</Label>
                <AddressFormGroup
                    addressData={{ countryCode: formData.countryCode, address: formData.address, city: formData.city, region: formData.region, zipCode: formData.zipCode, address_details: formData.address_details, lat: formData.lat, lng: formData.lng }}
                    onChange={(d) => setFormData({ ...formData, countryCode: d.countryCode, address: d.address, city: d.city, region: d.region, zipCode: d.zipCode, address_details: d.address_details, lat: d.lat, lng: d.lng })}
                />
            </div>

            {/* Config artisan */}
            {formData.store_type === "ARTISAN" && (
                <div className="space-y-3 pt-2 border-t">
                    <Label className="font-semibold">Configuration du service artisanal</Label>
                    <div className="grid grid-cols-2 gap-2">
                        <div>
                            <Label className="text-xs text-gray-500">Ouverture</Label>
                            <Input type="time" value={formData.working_hours_start} onChange={(e) => setFormData({ ...formData, working_hours_start: e.target.value })} />
                        </div>
                        <div>
                            <Label className="text-xs text-gray-500">Fermeture</Label>
                            <Input type="time" value={formData.working_hours_end} onChange={(e) => setFormData({ ...formData, working_hours_end: e.target.value })} />
                        </div>
                    </div>
                    <div className="flex items-center gap-2">
                        <Input type="number" value={formData.service_zone_radius} onChange={(e) => setFormData({ ...formData, service_zone_radius: Number(e.target.value) })} className="w-20" />
                        <span className="text-sm text-gray-500">km de rayon d'intervention</span>
                    </div>
                    <Select value={formData.service_location_type} onValueChange={(v) => setFormData({ ...formData, service_location_type: v })}>
                        <SelectTrigger><SelectValue /></SelectTrigger>
                        <SelectContent>
                            <SelectItem value="home">Je me déplace chez le client</SelectItem>
                            <SelectItem value="shop">Client vient chez moi</SelectItem>
                            <SelectItem value="both">Les deux</SelectItem>
                        </SelectContent>
                    </Select>
                </div>
            )}
        </div>
    );

    const _renderArtisanServiceConfig_REMOVED = () => (
        <div className="space-y-4">
            <div>
                <Label className="text-lg font-semibold">Configuration du Service</Label>
                <p className="text-sm text-gray-500 mt-1">Paramètres spécifiques pour votre activité artisanale</p>
            </div>

            {/* Horaires de travail */}
            <div className="space-y-2">
                <Label>Horaires de Travail</Label>
                <div className="grid grid-cols-2 gap-2">
                    <div>
                        <Label className="text-xs text-gray-500">Ouverture</Label>
                        <Input
                            type="time"
                            value={formData.working_hours_start}
                            onChange={(e) => setFormData({ ...formData, working_hours_start: e.target.value })}
                        />
                    </div>
                    <div>
                        <Label className="text-xs text-gray-500">Fermeture</Label>
                        <Input
                            type="time"
                            value={formData.working_hours_end}
                            onChange={(e) => setFormData({ ...formData, working_hours_end: e.target.value })}
                        />
                    </div>
                </div>
            </div>

            {/* Zone d'intervention */}
            <div className="space-y-2">
                <Label>Zone d'Intervention</Label>
                <div className="flex items-center gap-2">
                    <Input
                        type="number"
                        value={formData.service_zone_radius}
                        onChange={(e) => setFormData({ ...formData, service_zone_radius: Number(e.target.value) })}
                        placeholder="10"
                        className="w-24"
                    />
                    <span className="text-sm text-gray-500">km autour de votre localisation</span>
                </div>
            </div>

            {/* Type de service */}
            <div className="space-y-2">
                <Label>Où fournissez-vous vos services ?</Label>
                <Select
                    value={formData.service_location_type}
                    onValueChange={(v) => setFormData({ ...formData, service_location_type: v })}
                >
                    <SelectTrigger>
                        <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                        <SelectItem value="home">
                            <div className="flex flex-col items-start">
                                <span className="font-medium">Je me déplace chez le client</span>
                                <span className="text-xs text-gray-500">Service à domicile uniquement</span>
                            </div>
                        </SelectItem>
                        <SelectItem value="shop">
                            <div className="flex flex-col items-start">
                                <span className="font-medium">Client vient chez moi</span>
                                <span className="text-xs text-gray-500">Dans mon local/atelier</span>
                            </div>
                        </SelectItem>
                        <SelectItem value="both">
                            <div className="flex flex-col items-start">
                                <span className="font-medium">Les deux</span>
                                <span className="text-xs text-gray-500">Flexible selon le client</span>
                            </div>
                        </SelectItem>
                    </SelectContent>
                </Select>
            </div>

            {/* Créneaux simultanés */}
            <div className="space-y-2">
                <Label>Nombre de créneaux simultanés</Label>
                <Input
                    type="number"
                    min="1"
                    value={formData.parallel_slots}
                    onChange={(e) => setFormData({ ...formData, parallel_slots: Number(e.target.value) })}
                    placeholder="1"
                />
                <p className="text-xs text-gray-500">
                    Combien de clients pouvez-vous servir en même temps ? (Ex: 2 coiffeurs = 2 créneaux)
                </p>
            </div>

            <div className="p-3 border border-blue-200 rounded bg-blue-50">
                <p className="text-sm text-blue-800">
                    💡 Ces paramètres seront utilisés pour générer automatiquement votre calendrier de réservation.
                </p>
            </div>
        </div>
    );

    const renderStep4 = () => (
        <div className="space-y-6">
            <div className="p-4 border rounded bg-blue-50 border-blue-100">
                <h4 className="font-semibold text-blue-800 mb-2 flex items-center gap-2">
                    <FileText className="h-4 w-4" /> Vérification Légale
                </h4>
                <p className="text-sm text-blue-600 mb-4">
                    Pour activer votre boutique, nous avons besoin d'une preuve d'identité ou de patente.
                </p>
                <Input
                    type="file"
                    accept=".pdf,.jpg,.jpeg,.png"
                    onChange={async (e) => {
                        const file = e.target.files[0];
                        if (!file) return;
                        if (file.size > 5 * 1024 * 1024) { toast.error("Fichier trop volumineux (> 5MB)"); return; }
                        try {
                            const fd = new FormData();
                            fd.append("file", file);
                            const res = await axios.post(`${API_URL}/uploads?folder=documents`, fd);
                            setFormData(prev => ({ ...prev, legal_docs: file, legal_docs_url: res.data.url }));
                            toast.success("Document téléchargé !");
                        } catch {
                            toast.error("Erreur lors de l'envoi du document");
                        }
                    }}
                />
                {formData.legal_docs_url && (
                    <p className="text-xs text-green-600 mt-1">✓ Document reçu : {formData.legal_docs?.name}</p>
                )}
            </div>

            <div className="p-4 border rounded bg-yellow-50 border-yellow-100">
                <h4 className="font-semibold text-yellow-800 mb-2 flex items-center gap-2">
                    <CreditCard className="h-4 w-4" /> Activation Payante
                </h4>
                <p className="text-sm text-yellow-600 mb-2">
                    Frais d'activation annuel : <strong>2500 HTG</strong>
                </p>
                <p className="text-xs text-gray-500">
                    Votre boutique sera créée en attente de validation. Le paiement sera traité à l'étape suivante.
                </p>
            </div>
        </div>
    );

    return (
        <div className="min-h-screen bg-background">
            <Navbar />

            <div className="container mx-auto px-4 md:px-6 lg:px-8 max-w-7xl py-8">
                <div className="flex items-center justify-between mb-8">
                    <div>
                        <h1 className="font-heading font-bold text-3xl md:text-4xl text-foreground mb-2">
                            Mes boutiques
                        </h1>
                        <p className="text-muted-foreground">
                            Gérez vos boutiques et vos produits
                        </p>
                    </div>

                    <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
                        <DialogTrigger asChild>
                            <Button onClick={resetForm}>
                                <Plus className="mr-2 h-4 w-4" />
                                Créer une boutique
                            </Button>
                        </DialogTrigger>
                        <DialogContent className="max-w-2xl flex flex-col max-h-[90vh]">
                            <DialogHeader className="shrink-0">
                                <DialogTitle>Créer votre boutique OmniCart</DialogTitle>
                            </DialogHeader>

                            <div className="shrink-0 px-1 pt-1">
                                {renderStepper()}
                            </div>

                            <div className="flex-1 overflow-y-auto py-4 pr-1">
                                {step === 1 && renderWelcome()}
                                {step === 2 && renderKYC()}
                                {step === 3 && renderContract()}
                                {step === 4 && renderStoreInfo()}
                            </div>

                            <div className="flex justify-between shrink-0 pt-4 border-t">
                                <Button variant="outline" onClick={handleBack} disabled={step === 1 || step === 3 || step === 4}>Précédent</Button>

                                {step === 1 && (
                                    <div className="flex gap-2">
                                        <Button variant="outline" onClick={() => { setCompletedSteps(new Set([1])); setStep(4); }} className="text-sm">
                                            Paramétrer ma boutique d'abord
                                        </Button>
                                        <Button onClick={() => { setCompletedSteps(new Set([1])); setStep(2); }} className="bg-orange-500 hover:bg-orange-600">Commencer</Button>
                                    </div>
                                )}
                                {step === 2 && null /* bouton dans renderKYC */}
                                {step === 3 && null /* bouton dans renderContract */}
                                {step === 4 && (
                                    <Button onClick={handleCreateStore} disabled={creating || !formData.name} className="bg-green-600 hover:bg-green-700">
                                        {creating ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Création...</> : "Créer ma boutique"}
                                    </Button>
                                )}
                            </div>
                        </DialogContent>
                    </Dialog>
                </div>

                {/* Existing Store List Logic */}
                {/* ... Reuse previous card logic but add STATUS BADGES ... */}
                {/* Simplified List for clarity in this update */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {stores.map(store => (
                        <Card key={store.id} className="overflow-hidden hover:shadow-lg transition-shadow">
                            {/* Banner and Logo */}
                            <div className="h-32 bg-gray-200 relative">
                                {store.banner_url ? (
                                    <img src={store.banner_url} alt="Bannière" className="w-full h-full object-cover" />
                                ) : (
                                    <div className="w-full h-full flex items-center justify-center text-gray-400">
                                        <Store className="h-12 w-12 opacity-20" />
                                    </div>
                                )}

                                {/* Status Overlays */}
                                {!store.is_paid && store.status !== 'REJECTED' && (
                                    <div className="absolute inset-0 bg-gray-800/80 flex items-center justify-center flex-col gap-2 p-4">
                                        <span className="text-white font-bold">Paiement en attente</span>
                                        <Button size="sm" onClick={() => handlePay(store.id)} className="bg-green-600 hover:bg-green-700">
                                            Payer (2500 HTG)
                                        </Button>
                                    </div>
                                )}
                                {store.is_paid && store.status === 'PENDING_APPROVAL' && (
                                    <div className="absolute inset-0 bg-yellow-500/80 flex items-center justify-center text-white font-bold">
                                        En attente de validation
                                    </div>
                                )}


                                {/* Logo Overlay */}
                                <div className="absolute -bottom-8 left-6">
                                    <div className="w-16 h-16 rounded-full border-4 border-white bg-white shadow-md overflow-hidden">
                                        {store.logo_url ? (
                                            <img src={store.logo_url} alt="Logo" className="w-full h-full object-cover" />
                                        ) : (
                                            <div className="w-full h-full flex items-center justify-center bg-gray-100 text-xl font-bold text-gray-500">
                                                {store.name.charAt(0)}
                                            </div>
                                        )}
                                    </div>
                                </div>
                            </div>

                            <CardContent className="p-6 pt-10">
                                <div className="flex items-center gap-2">
                                    <h3 className="font-bold text-lg">{store.name}</h3>
                                    {store.is_omnicart_visited && (
                                        <TooltipProvider>
                                            <Tooltip>
                                                <TooltipTrigger>
                                                    <ShieldCheck className="h-5 w-5 text-indigo-600" />
                                                </TooltipTrigger>
                                                <TooltipContent>
                                                    <p>Visité par OmniCart : Un membre de l'équipe OmniCart a visité physiquement cette boutique.</p>
                                                </TooltipContent>
                                            </Tooltip>
                                        </TooltipProvider>
                                    )}
                                    {store.has_legal_docs && (
                                        <TooltipProvider>
                                            <Tooltip>
                                                <TooltipTrigger>
                                                    <FileText className="h-5 w-5 text-green-600" />
                                                </TooltipTrigger>
                                                <TooltipContent>
                                                    <p>Documents légaux vérifiés : Cette boutique a fourni et fait vérifier tous ses documents légaux par OmniCart.</p>
                                                </TooltipContent>
                                            </Tooltip>
                                        </TooltipProvider>
                                    )}
                                </div>
                                <div className="flex gap-2 mb-4 mt-2">
                                    <Badge variant="outline">{store.store_type}</Badge>
                                    {getStatusBadge(store)}
                                </div>

                                {/* Conditional Actions Based on Status */}
                                {store.status === 'DRAFT' && (
                                    <Button className="w-full" variant="outline" onClick={() => navigateToDashboard(store)}>
                                        <FileText className="mr-2 h-4 w-4" />
                                        Compléter la demande
                                    </Button>
                                )}

                                {store.status === 'PENDING_APPROVAL' && !store.is_paid && (
                                    <div className="space-y-2">
                                        <Button className="w-full bg-green-600 hover:bg-green-700" onClick={() => handlePay(store.id)}>
                                            <CreditCard className="mr-2 h-4 w-4" />
                                            Payer 2500 HTG
                                        </Button>
                                        <Button className="w-full" variant="outline" size="sm" onClick={() => navigateToDashboard(store)}>
                                            Modifier avant paiement
                                        </Button>
                                    </div>
                                )}

                                {store.status === 'PENDING_APPROVAL' && store.is_paid && (
                                    <div className="w-full p-3 bg-yellow-50 border border-yellow-200 rounded-md text-center">
                                        <Clock className="h-5 w-5 mx-auto mb-1 text-yellow-600" />
                                        <p className="text-sm text-yellow-800 font-medium">En attente validation admin</p>
                                        <p className="text-xs text-yellow-600 mt-1 mb-2">Vous serez notifié sous 48h</p>
                                        <Button className="w-full" variant="outline" size="sm" onClick={() => navigateToDashboard(store)}>
                                            Accéder au Dashboard
                                        </Button>
                                    </div>
                                )}

                                {store.status === 'ACTIVE' && (() => {
                                    const sub = subscriptions[store.id];
                                    return (
                                        <div className="space-y-2">
                                            {sub && sub.subscription_status === 'free' && (
                                                <div className="p-2 bg-blue-50 border border-blue-200 rounded text-xs text-blue-800">
                                                    <span className="font-semibold">Palier gratuit</span> — {sub.product_count}/{sub.free_limit} produit. <a href="/subscription" className="underline font-medium">Souscrire (5 000 HTG/an)</a>
                                                </div>
                                            )}
                                            {sub && sub.subscription_status === 'grace_period' && (
                                                <div className="p-2 bg-orange-50 border border-orange-200 rounded text-xs text-orange-800">
                                                    <AlertTriangle className="inline h-3 w-3 mr-1" />
                                                    <span className="font-semibold">Abonnement expiré</span> — période de grâce jusqu'au {new Date(sub.grace_period_ends_at).toLocaleDateString('fr-HT')}. <a href="/subscription" className="underline font-medium">Renouveler</a>
                                                </div>
                                            )}
                                            {sub && sub.subscription_status === 'expired' && (
                                                <div className="p-2 bg-red-50 border border-red-200 rounded text-xs text-red-800">
                                                    <XCircle className="inline h-3 w-3 mr-1" />
                                                    <span className="font-semibold">Abonnement expiré</span> — produits dépubliés. <a href="/subscription" className="underline font-medium">Renouveler</a>
                                                </div>
                                            )}
                                            <Button className="w-full" onClick={() => navigateToDashboard(store)}>
                                                <Store className="mr-2 h-4 w-4" />
                                                {store.store_type === 'ARTISAN' ? 'Gérer mes services' : 'Gérer l\'inventaire'}
                                            </Button>
                                        </div>
                                    );
                                })()}

                                {(store.status === 'REJECTED' || store.status === 'SUSPENDED') && (
                                    <div className="space-y-2">
                                        <div className="w-full p-2 bg-red-50 border border-red-200 rounded text-xs text-red-700">
                                            <strong>Raison:</strong> {store.rejection_reason || "Documents manquants ou invalides"}
                                        </div>
                                        <div className="grid grid-cols-2 gap-2">
                                            <Button variant="outline" size="sm" onClick={() => navigateToDashboard(store)}>
                                                Accéder au Dashboard
                                            </Button>
                                            <Button size="sm" className="bg-green-600 hover:bg-green-700" onClick={() => handlePay(store.id)}>
                                                Payer (2500 G)
                                            </Button>
                                        </div>
                                        <p className="text-[10px] text-center text-gray-500">
                                            {store.status === 'REJECTED' ? "Remboursé. Paiement requis pour nouvelle demande." : "Boutique suspendue. Payez pour réactiver."}
                                        </p>
                                    </div>
                                )}
                            </CardContent>
                        </Card>
                    ))}
                </div>
            </div>
            <Footer />
        </div>
    );
}
