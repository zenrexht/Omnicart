import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../config/theme.dart';
import '../../models/address.dart';
import '../../providers/auth_provider.dart';
import '../../services/api_service.dart';
import '../../widgets/google_places_field.dart';
import '../../widgets/loading_shimmer.dart';

class AddressBookScreen extends StatefulWidget {
  const AddressBookScreen({super.key});

  @override
  State<AddressBookScreen> createState() => _AddressBookScreenState();
}

class _AddressBookScreenState extends State<AddressBookScreen> {
  static const _departments = [
    'Ouest', 'Sud', 'Nord', 'Artibonite', 'Centre',
    'Nord-Ouest', 'Nord-Est', 'Sud-Est', 'Nippes', "Grand'Anse",
  ];

  void _showForm({Address? existing}) {
    final labelCtrl = TextEditingController(text: existing?.label);
    final nameCtrl = TextEditingController(text: existing?.recipientName);
    final phoneCtrl = TextEditingController(text: existing?.phone);
    final streetCtrl = TextEditingController(text: existing?.street);
    final cityCtrl = TextEditingController(text: existing?.city);
    final aptCtrl = TextEditingController(text: existing?.aptSuite);
    String dept = existing?.department ?? 'Ouest';
    double? placeLat = existing?.lat;
    double? placeLng = existing?.lng;
    bool isSaving = false;
    final formKey = GlobalKey<FormState>();

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setModalState) {
            Future<void> save() async {
              if (!formKey.currentState!.validate()) return;
              setModalState(() => isSaving = true);

              final authProvider = context.read<AuthProvider>();
              final current = List<Address>.from(authProvider.savedAddresses);

              final baseAddress = Address(
                id: existing?.id ?? DateTime.now().millisecondsSinceEpoch.toString(),
                label: labelCtrl.text.trim(),
                recipientName: nameCtrl.text.trim(),
                phone: phoneCtrl.text.trim(),
                street: streetCtrl.text.trim(),
                city: cityCtrl.text.trim(),
                department: dept,
                aptSuite: aptCtrl.text.trim().isEmpty ? null : aptCtrl.text.trim(),
                isDefault: current.isEmpty,
              );

              // Use Google Places coords if available (precise), otherwise fallback to Nominatim
              double? lat = placeLat;
              double? lng = placeLng;
              if (lat == null || lng == null) {
                try {
                  final api = await ApiService.getInstance();
                  final coords = await api.geocodeAddress(baseAddress.geocodeQuery);
                  if (coords != null) {
                    lat = coords.lat;
                    lng = coords.lng;
                  }
                } catch (_) {}
              }

              final newAddr = baseAddress.copyWith(lat: lat, lng: lng);

              if (existing != null) {
                final idx = current.indexWhere((a) => a.id == existing.id);
                if (idx >= 0) current[idx] = newAddr;
              } else {
                current.add(newAddr);
              }
              await authProvider.saveAddresses(current);

              if (!ctx.mounted) return;
              Navigator.pop(ctx);
              if (!context.mounted) return;
              ScaffoldMessenger.of(context).showSnackBar(
                SnackBar(
                  content: Text(existing == null ? 'Adresse ajoutée !' : 'Adresse mise à jour !'),
                  backgroundColor: AppTheme.secondary,
                ),
              );
            }

            return Padding(
              padding: EdgeInsets.only(
                bottom: MediaQuery.of(ctx).viewInsets.bottom + 20,
                left: 20,
                right: 20,
                top: 20,
              ),
              child: Form(
                key: formKey,
                child: SingleChildScrollView(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(
                            existing == null ? 'Ajouter une adresse' : 'Modifier l\'adresse',
                            style: Theme.of(ctx).textTheme.titleLarge,
                          ),
                          IconButton(
                            icon: const Icon(Icons.close_rounded),
                            onPressed: () => Navigator.pop(ctx),
                          ),
                        ],
                      ),
                      const SizedBox(height: 16),
                      TextFormField(
                        controller: labelCtrl,
                        textCapitalization: TextCapitalization.sentences,
                        decoration: const InputDecoration(
                          labelText: 'Nom de l\'adresse',
                          hintText: 'ex: Maison, Bureau...',
                          prefixIcon: Icon(Icons.label_outline_rounded),
                        ),
                        validator: (v) => v?.trim().isEmpty == true ? 'Champ requis' : null,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: nameCtrl,
                        textCapitalization: TextCapitalization.words,
                        decoration: const InputDecoration(
                          labelText: 'Nom du destinataire',
                          prefixIcon: Icon(Icons.person_outlined),
                        ),
                        validator: (v) => v?.trim().isEmpty == true ? 'Champ requis' : null,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: phoneCtrl,
                        keyboardType: TextInputType.phone,
                        decoration: const InputDecoration(
                          labelText: 'Téléphone',
                          prefixIcon: Icon(Icons.phone_outlined),
                        ),
                        validator: (v) => v?.trim().isEmpty == true ? 'Champ requis' : null,
                      ),
                      const SizedBox(height: 12),

                      // ── Google Places search field (captures GPS coords) ──
                      GooglePlacesField(
                        controller: streetCtrl,
                        validator: (v) => v?.trim().isEmpty == true ? 'Champ requis' : null,
                        onPlaceSelected: ({
                          required String street,
                          required String city,
                          required String department,
                          required double lat,
                          required double lng,
                        }) {
                          setModalState(() {
                            if (city.isNotEmpty) cityCtrl.text = city;
                            if (department.isNotEmpty) {
                              final normalized = department
                                  .replaceAll("'", "'")
                                  .replaceAll("Grand-Anse", "Grand'Anse");
                              final matched = _departments.firstWhere(
                                (d) => d.toLowerCase() == normalized.toLowerCase(),
                                orElse: () => '',
                              );
                              if (matched.isNotEmpty) dept = matched;
                            }
                            placeLat = lat;
                            placeLng = lng;
                          });
                        },
                      ),

                      const SizedBox(height: 12),
                      DropdownButtonFormField<String>(
                        value: dept,
                        decoration: const InputDecoration(
                          labelText: 'Département',
                          prefixIcon: Icon(Icons.map_outlined),
                        ),
                        items: _departments
                            .map((d) => DropdownMenuItem(value: d, child: Text(d)))
                            .toList(),
                        onChanged: (v) => setModalState(() => dept = v!),
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: cityCtrl,
                        textCapitalization: TextCapitalization.words,
                        decoration: const InputDecoration(
                          labelText: 'Ville',
                          prefixIcon: Icon(Icons.location_city_outlined),
                        ),
                        validator: (v) => v?.trim().isEmpty == true ? 'Champ requis' : null,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: aptCtrl,
                        decoration: const InputDecoration(
                          labelText: 'Apt, Suite (optionnel)',
                          prefixIcon: Icon(Icons.door_front_door_outlined),
                        ),
                      ),
                      // Show GPS badge when coords are available
                      if (placeLat != null && placeLng != null) ...[
                        const SizedBox(height: 12),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                          decoration: BoxDecoration(
                            color: AppTheme.secondary.withValues(alpha: 0.08),
                            borderRadius: BorderRadius.circular(10),
                            border: Border.all(color: AppTheme.secondary.withValues(alpha: 0.3)),
                          ),
                          child: Row(
                            children: [
                              const Icon(Icons.gps_fixed_rounded, size: 14, color: AppTheme.secondary),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Coordonnées GPS précises enregistrées (${placeLat!.toStringAsFixed(5)}, ${placeLng!.toStringAsFixed(5)})',
                                  style: const TextStyle(fontSize: 11, color: AppTheme.secondary),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                      const SizedBox(height: 20),
                      ElevatedButton(
                        onPressed: isSaving ? null : save,
                        style: ElevatedButton.styleFrom(minimumSize: const Size(double.infinity, 52)),
                        child: isSaving
                            ? const SizedBox(
                                height: 20,
                                width: 20,
                                child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2),
                              )
                            : Text(existing == null ? 'Ajouter l\'adresse' : 'Sauvegarder'),
                      ),
                    ],
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }

  void _deleteAddress(Address address) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Supprimer l\'adresse'),
        content: const Text('Voulez-vous supprimer cette adresse ?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () async {
              Navigator.pop(context);
              final authProvider = context.read<AuthProvider>();
              final updated = authProvider.savedAddresses
                  .where((a) => a.id != address.id)
                  .toList();
              await authProvider.saveAddresses(updated);
            },
            style: TextButton.styleFrom(foregroundColor: AppTheme.error),
            child: const Text('Supprimer'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final addresses = context.watch<AuthProvider>().savedAddresses;

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        leading: BackButton(onPressed: () => context.pop()),
        title: const Text('Carnet d\'adresses'),
        actions: [
          TextButton.icon(
            onPressed: () => _showForm(),
            icon: const Icon(Icons.add_rounded, size: 18),
            label: const Text('Ajouter'),
          ),
        ],
      ),
      body: addresses.isEmpty
          ? EmptyStateWidget(
              message: 'Aucune adresse sauvegardée',
              subMessage: 'Ajoutez une adresse de livraison pour accélérer vos prochaines commandes',
              icon: Icons.location_off_outlined,
              onAction: () => _showForm(),
              actionLabel: 'Ajouter une adresse',
            )
          : ListView.separated(
              padding: const EdgeInsets.all(16),
              separatorBuilder: (_, __) => const SizedBox(height: 12),
              itemCount: addresses.length,
              itemBuilder: (context, index) {
                final address = addresses[index];
                return Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(16),
                    border: address.isDefault
                        ? Border.all(color: AppTheme.primary, width: 1.5)
                        : null,
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          const Icon(Icons.location_on_rounded, color: AppTheme.secondary, size: 20),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              address.label,
                              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                            ),
                          ),
                          if (address.isDefault)
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                              decoration: BoxDecoration(
                                color: AppTheme.primary.withOpacity(0.1),
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: const Text(
                                'Par défaut',
                                style: TextStyle(
                                  fontSize: 11,
                                  color: AppTheme.primary,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text(
                        address.recipientName,
                        style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500),
                      ),
                      Text(
                        address.street + (address.aptSuite != null ? ', ${address.aptSuite}' : ''),
                        style: const TextStyle(fontSize: 14, color: Color(0xFF4B5563)),
                      ),
                      Text(
                        '${address.city}, ${address.department}',
                        style: const TextStyle(fontSize: 14, color: Color(0xFF4B5563)),
                      ),
                      if (address.hasCoordinates)
                        Padding(
                          padding: const EdgeInsets.only(top: 3),
                          child: Row(
                            children: const [
                              Icon(Icons.gps_fixed_rounded, size: 11, color: AppTheme.secondary),
                              SizedBox(width: 4),
                              Text(
                                'Coordonnées GPS disponibles',
                                style: TextStyle(fontSize: 11, color: AppTheme.secondary),
                              ),
                            ],
                          ),
                        ),
                      const SizedBox(height: 4),
                      Row(
                        children: [
                          const Icon(Icons.phone_outlined, size: 14, color: AppTheme.textMuted),
                          const SizedBox(width: 4),
                          Text(address.phone, style: const TextStyle(fontSize: 13, color: AppTheme.textMuted)),
                        ],
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: OutlinedButton.icon(
                              onPressed: () => _showForm(existing: address),
                              icon: const Icon(Icons.edit_outlined, size: 16),
                              label: const Text('Modifier'),
                              style: OutlinedButton.styleFrom(minimumSize: const Size(0, 38)),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: OutlinedButton.icon(
                              onPressed: () => _deleteAddress(address),
                              icon: const Icon(Icons.delete_outline_rounded, size: 16),
                              label: const Text('Supprimer'),
                              style: OutlinedButton.styleFrom(
                                foregroundColor: AppTheme.error,
                                side: const BorderSide(color: AppTheme.error),
                                minimumSize: const Size(0, 38),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                );
              },
            ),
    );
  }
}
