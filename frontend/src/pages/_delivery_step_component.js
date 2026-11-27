// Delivery Configuration Step Component
// To be integrated into MyStoresPage.js wizard

const renderStep4 = () => {
    const { user } = useAuth();
    const walletBalance = user?.wallet_balance || 0;

    return (
        <div className="space-y-4">
            <div>
                <Label className="text-lg font-semibold">Configuration de Livraison</Label>
                <p className="text-sm text-gray-500 mt-1">Choisissez comment vous souhaitez gérer les livraisons</p>
            </div>

            <div className="space-y-2">
                <Label>Type de livraison *</Label>
                <Select value={formData.delivery_type} onValueChange={(v) => setFormData({ ...formData, delivery_type: v })}>
                    <SelectTrigger>
                        <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                        <SelectItem value="paid_store">
                            <div className="flex flex-col items-start">
                                <span className="font-medium">Type 1 - Payée par client / Vous livrez</span>
                                <span className="text-xs text-gray-500">Vous configurez le prix et livrez vous-même</span>
                            </div>
                        </SelectItem>
                        <SelectItem value="paid_third_party">
                            <div className="flex flex-col items-start">
                                <span className="font-medium">Type 2 - Payée par client / Tiers livre</span>
                                <span className="text-xs text-gray-500">DHL/FedEx livre, client paie les frais</span>
                            </div>
                        </SelectItem>
                        <SelectItem value="free_store">
                            <div className="flex flex-col items-start">
                                <span className="font-medium">Type 3 - Gratuite / Vous livrez</span>
                                <span className="text-xs text-gray-500">Livraison gratuite dans votre zone, vous livrez</span>
                            </div>
                        </SelectItem>
                        <SelectItem value="free_third_party" disabled={walletBalance < 1000}>
                            <div className="flex flex-col items-start">
                                <span className="font-medium">Type 4 - Gratuite / Tiers livre</span>
                                <span className="text-xs text-gray-500">
                                    {walletBalance < 1000
                                        ? `Nécessite wallet ≥ 1000 HTG (Actuel: ${walletBalance} HTG)`
                                        : "Livraison gratuite, vous payez le tiers"}
                                </span>
                            </div>
                        </SelectItem>
                    </SelectContent>
                </Select>
            </div>

            {/* Type 1 - Formule de prix */}
            {formData.delivery_type === 'paid_store' && (
                <div className="p-4 border rounded bg-blue-50 space-y-3">
                    <h4 className="font-semibold text-blue-800">Formule de Prix</h4>
                    <p className="text-xs text-blue-600">Prix = Base + (Poids × Prix/lb) + (Distance × Prix/km)</p>
                    <div className="grid grid-cols-3 gap-2">
                        <div>
                            <Label className="text-xs">Base (HTG)</Label>
                            <Input
                                type="number"
                                value={formData.base_price}
                                onChange={(e) => setFormData({ ...formData, base_price: Number(e.target.value) })}
                            />
                        </div>
                        <div>
                            <Label className="text-xs">Prix/lb (HTG)</Label>
                            <Input
                                type="number"
                                value={formData.price_per_lb}
                                onChange={(e) => setFormData({ ...formData, price_per_lb: Number(e.target.value) })}
                            />
                        </div>
                        <div>
                            <Label className="text-xs">Prix/km (HTG)</Label>
                            <Input
                                type="number"
                                value={formData.price_per_km}
                                onChange={(e) => setFormData({ ...formData, price_per_km: Number(e.target.value) })}
                            />
                        </div>
                    </div>
                </div>
            )}

            {/* Type 3 ou 4 - Zone gratuite */}
            {(formData.delivery_type === 'free_store' || formData.delivery_type === 'free_third_party') && (
                <div className="p-4 border rounded bg-green-50 space-y-3">
                    <h4 className="font-semibold text-green-800">Zone de Livraison Gratuite</h4>
                    <div>
                        <Label>Rayon (km)</Label>
                        <Input
                            type="number"
                            value={formData.free_delivery_radius}
                            onChange={(e) => setFormData({ ...formData, free_delivery_radius: Number(e.target.value) })}
                            placeholder="Ex: 5"
                        />
                        <p className="text-xs text-green-600 mt-1">
                            Clients hors de cette zone paieront les frais de livraison
                        </p>
                    </div>
                </div>
            )}

            {/* Type 4 - Avertissement */}
            {formData.delivery_type === 'free_third_party' && (
                <div className="p-3 border border-orange-200 rounded bg-orange-50">
                    <div className="flex gap-2">
                        <AlertTriangle className="h-5 w-5 text-orange-600 flex-shrink-0 mt-0.5" />
                        <div className="text-sm text-orange-800">
                            <p className="font-semibold">Produits non retournables</p>
                            <p className="text-xs mt-1">
                                Les produits avec ce mode de livraison ne peuvent pas être retournés.
                                Les frais seront déduits de votre wallet à chaque commande.
                            </p>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};
