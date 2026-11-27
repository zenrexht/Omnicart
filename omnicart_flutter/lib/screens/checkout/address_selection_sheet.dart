import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../config/theme.dart';
import '../../models/address.dart';
import '../../providers/auth_provider.dart';
import '../../services/api_service.dart';
import '../../widgets/google_places_field.dart';

class AddressSelectionSheet extends StatefulWidget {
  const AddressSelectionSheet({super.key});

  static Future<Address?> show(BuildContext context) {
    return showModalBottomSheet<Address>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => const AddressSelectionSheet(),
    );
  }

  @override
  State<AddressSelectionSheet> createState() => _AddressSelectionSheetState();
}

class _AddressSelectionSheetState extends State<AddressSelectionSheet> {
  String? _selectedId;
  bool _showForm = false;
  Address? _editingAddress;
  bool _isSaving = false;

  // GPS coords received from Google Places (bypasses Nominatim)
  double? _placeLat;
  double? _placeLng;

  // Form
  final _formKey = GlobalKey<FormState>();
  final _labelCtrl = TextEditingController();
  final _nameCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController();
  final _streetCtrl = TextEditingController();
  final _cityCtrl = TextEditingController();
  final _aptCtrl = TextEditingController();
  String _dept = 'Ouest';

  static const _departments = [
    'Ouest', 'Sud', 'Nord', 'Artibonite', 'Centre',
    'Nord-Ouest', 'Nord-Est', 'Sud-Est', 'Nippes', "Grand'Anse",
  ];

  @override
  void dispose() {
    _labelCtrl.dispose();
    _nameCtrl.dispose();
    _phoneCtrl.dispose();
    _streetCtrl.dispose();
    _cityCtrl.dispose();
    _aptCtrl.dispose();
    super.dispose();
  }

  void _openForm({Address? existing}) {
    _editingAddress = existing;
    _placeLat = existing?.lat;
    _placeLng = existing?.lng;
    if (existing != null) {
      _labelCtrl.text = existing.label;
      _nameCtrl.text = existing.recipientName;
      _phoneCtrl.text = existing.phone;
      _streetCtrl.text = existing.street;
      _cityCtrl.text = existing.city;
      _aptCtrl.text = existing.aptSuite ?? '';
      _dept = existing.department;
    } else {
      _labelCtrl.clear();
      _nameCtrl.text = context.read<AuthProvider>().user?.fullName ?? '';
      _phoneCtrl.text = context.read<AuthProvider>().user?.phone ?? '';
      _streetCtrl.clear();
      _cityCtrl.clear();
      _aptCtrl.clear();
      _dept = 'Ouest';
    }
    setState(() => _showForm = true);
  }

  Future<void> _saveForm() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _isSaving = true);

    final authProvider = context.read<AuthProvider>();
    final current = List<Address>.from(authProvider.savedAddresses);

    final baseAddress = Address(
      id: _editingAddress?.id ?? DateTime.now().millisecondsSinceEpoch.toString(),
      label: _labelCtrl.text.trim(),
      recipientName: _nameCtrl.text.trim(),
      phone: _phoneCtrl.text.trim(),
      street: _streetCtrl.text.trim(),
      city: _cityCtrl.text.trim(),
      department: _dept,
      aptSuite: _aptCtrl.text.trim().isEmpty ? null : _aptCtrl.text.trim(),
      isDefault: current.isEmpty,
    );

    // Use Google Places coords if available (precise), otherwise fallback to Nominatim
    double? lat = _placeLat;
    double? lng = _placeLng;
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

    final newAddress = baseAddress.copyWith(lat: lat, lng: lng);

    if (_editingAddress != null) {
      final idx = current.indexWhere((a) => a.id == _editingAddress!.id);
      if (idx >= 0) current[idx] = newAddress;
    } else {
      current.add(newAddress);
    }

    await authProvider.saveAddresses(current);

    if (mounted) {
      setState(() {
        _isSaving = false;
        _showForm = false;
        _selectedId = newAddress.id;
        _editingAddress = null;
        _placeLat = null;
        _placeLng = null;
      });
    }
  }

  Future<void> _deleteAddress(Address address) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Supprimer l\'adresse'),
        content: Text('Supprimer "${address.label}" ?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: TextButton.styleFrom(foregroundColor: AppTheme.error),
            child: const Text('Supprimer'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    final authProvider = context.read<AuthProvider>();
    final updated = authProvider.savedAddresses.where((a) => a.id != address.id).toList();
    await authProvider.saveAddresses(updated);
    if (mounted && _selectedId == address.id) {
      setState(() => _selectedId = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    return DraggableScrollableSheet(
      initialChildSize: 0.75,
      minChildSize: 0.5,
      maxChildSize: 0.95,
      builder: (ctx, scrollController) {
        return Container(
          decoration: const BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
          ),
          child: Column(
            children: [
              // Handle
              Container(
                margin: const EdgeInsets.only(top: 12),
                width: 40,
                height: 4,
                decoration: BoxDecoration(
                  color: const Color(0xFFE5E7EB),
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
              // Header
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 16, 8, 8),
                child: Row(
                  children: [
                    if (_showForm)
                      IconButton(
                        icon: const Icon(Icons.arrow_back_rounded),
                        onPressed: () => setState(() {
                          _showForm = false;
                          _editingAddress = null;
                          _placeLat = null;
                          _placeLng = null;
                        }),
                        padding: EdgeInsets.zero,
                        constraints: const BoxConstraints(),
                      ),
                    if (_showForm) const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        _showForm
                            ? (_editingAddress == null ? 'Nouvelle adresse' : 'Modifier l\'adresse')
                            : 'Mes adresses',
                        style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
                      ),
                    ),
                    IconButton(
                      icon: const Icon(Icons.close_rounded),
                      onPressed: () => Navigator.pop(context),
                    ),
                  ],
                ),
              ),
              const Divider(height: 1),
              Expanded(
                child: _showForm
                    ? _buildForm(scrollController)
                    : _buildList(scrollController),
              ),
              if (!_showForm) _buildConfirmButton(),
            ],
          ),
        );
      },
    );
  }

  Widget _buildList(ScrollController scrollController) {
    final addresses = context.watch<AuthProvider>().savedAddresses;

    return ListView(
      controller: scrollController,
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
      children: [
        ...addresses.map((a) => _buildAddressCard(a)),
        const SizedBox(height: 8),
        OutlinedButton.icon(
          onPressed: () => _openForm(),
          icon: const Icon(Icons.add_rounded, size: 18),
          label: const Text('Ajouter une nouvelle adresse'),
          style: OutlinedButton.styleFrom(
            foregroundColor: AppTheme.primary,
            side: const BorderSide(color: AppTheme.primary),
            minimumSize: const Size(double.infinity, 52),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          ),
        ),
      ],
    );
  }

  Widget _buildAddressCard(Address address) {
    final isSelected = _selectedId == address.id;
    return GestureDetector(
      onTap: () => setState(() => _selectedId = address.id),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 180),
        margin: const EdgeInsets.only(bottom: 10),
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: isSelected
              ? AppTheme.primary.withValues(alpha: 0.04)
              : Colors.white,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(
            color: isSelected ? AppTheme.primary : const Color(0xFFE5E7EB),
            width: isSelected ? 2 : 1,
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  Icons.location_on_rounded,
                  size: 18,
                  color: isSelected ? AppTheme.primary : AppTheme.textMuted,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    address.label,
                    style: TextStyle(
                      fontWeight: FontWeight.w700,
                      fontSize: 14,
                      color: isSelected ? AppTheme.primary : AppTheme.onBackground,
                    ),
                  ),
                ),
                if (address.isDefault)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                    decoration: BoxDecoration(
                      color: AppTheme.secondary.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: const Text(
                      'Par défaut',
                      style: TextStyle(
                        fontSize: 10,
                        color: AppTheme.secondary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                if (isSelected)
                  const Padding(
                    padding: EdgeInsets.only(left: 8),
                    child: Icon(Icons.check_circle_rounded, size: 18, color: AppTheme.primary),
                  ),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              address.street + (address.aptSuite != null ? ', ${address.aptSuite}' : ''),
              style: const TextStyle(fontSize: 13, color: Color(0xFF4B5563)),
            ),
            Text(
              '${address.city}, ${address.department}, ${address.country}',
              style: const TextStyle(fontSize: 13, color: Color(0xFF4B5563)),
            ),
            // GPS coords indicator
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
                const Icon(Icons.person_outline_rounded, size: 13, color: AppTheme.textMuted),
                const SizedBox(width: 4),
                Text(address.recipientName,
                    style: const TextStyle(fontSize: 12, color: AppTheme.textMuted)),
                const SizedBox(width: 12),
                const Icon(Icons.phone_outlined, size: 13, color: AppTheme.textMuted),
                const SizedBox(width: 4),
                Text(address.phone,
                    style: const TextStyle(fontSize: 12, color: AppTheme.textMuted)),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () => _openForm(existing: address),
                    icon: const Icon(Icons.edit_outlined, size: 14),
                    label: const Text('Modifier'),
                    style: OutlinedButton.styleFrom(
                      minimumSize: const Size(0, 34),
                      textStyle: const TextStyle(fontSize: 12),
                      padding: const EdgeInsets.symmetric(horizontal: 10),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () => _deleteAddress(address),
                    icon: const Icon(Icons.delete_outline_rounded, size: 14),
                    label: const Text('Supprimer'),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: AppTheme.error,
                      side: const BorderSide(color: AppTheme.error),
                      minimumSize: const Size(0, 34),
                      textStyle: const TextStyle(fontSize: 12),
                      padding: const EdgeInsets.symmetric(horizontal: 10),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildForm(ScrollController scrollController) {
    return SingleChildScrollView(
      controller: scrollController,
      padding: EdgeInsets.only(
        left: 16,
        right: 16,
        top: 12,
        bottom: MediaQuery.of(context).viewInsets.bottom + 100,
      ),
      child: Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextFormField(
              controller: _labelCtrl,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(
                labelText: 'Nom de l\'adresse',
                hintText: 'ex: Maison, Bureau...',
                prefixIcon: Icon(Icons.label_outline_rounded),
              ),
              validator: (v) => v?.trim().isEmpty == true ? 'Champ requis' : null,
            ),
            const SizedBox(height: 14),
            TextFormField(
              controller: _nameCtrl,
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(
                labelText: 'Nom du destinataire',
                prefixIcon: Icon(Icons.person_outlined),
              ),
              validator: (v) => v?.trim().isEmpty == true ? 'Champ requis' : null,
            ),
            const SizedBox(height: 14),
            TextFormField(
              controller: _phoneCtrl,
              keyboardType: TextInputType.phone,
              decoration: const InputDecoration(
                labelText: 'Téléphone',
                hintText: '+509 XXXX-XXXX',
                prefixIcon: Icon(Icons.phone_outlined),
              ),
              validator: (v) => v?.trim().isEmpty == true ? 'Champ requis' : null,
            ),
            const SizedBox(height: 14),
            // Country (locked)
            const Text(
              'Pays de résidence',
              style: TextStyle(fontSize: 12, color: AppTheme.textMuted, fontWeight: FontWeight.w500),
            ),
            const SizedBox(height: 6),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
              decoration: BoxDecoration(
                border: Border.all(color: const Color(0xFFE5E7EB)),
                borderRadius: BorderRadius.circular(12),
                color: const Color(0xFFF9FAFB),
              ),
              child: const Row(
                children: [
                  Icon(Icons.flag_outlined, size: 18, color: AppTheme.textMuted),
                  SizedBox(width: 10),
                  Text('Haiti', style: TextStyle(fontWeight: FontWeight.w500)),
                  Spacer(),
                  Icon(Icons.lock_outline_rounded, size: 14, color: AppTheme.textMuted),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // ── Google Places search field ─────────────────────────────────
            GooglePlacesField(
              controller: _streetCtrl,
              validator: (v) => v?.trim().isEmpty == true ? 'Champ requis' : null,
              onPlaceSelected: ({
                required String street,
                required String city,
                required String department,
                required double lat,
                required double lng,
              }) {
                setState(() {
                  if (city.isNotEmpty) _cityCtrl.text = city;
                  if (department.isNotEmpty) {
                    // Match department name (handle Google's variations)
                    final normalized = department
                        .replaceAll("'", "'")
                        .replaceAll("Grand-Anse", "Grand'Anse");
                    final matched = _departments.firstWhere(
                      (d) => d.toLowerCase() == normalized.toLowerCase(),
                      orElse: () => '',
                    );
                    if (matched.isNotEmpty) _dept = matched;
                  }
                  _placeLat = lat;
                  _placeLng = lng;
                });
              },
            ),

            const SizedBox(height: 14),
            // Department (still editable for correction)
            DropdownButtonFormField<String>(
              value: _dept,
              decoration: const InputDecoration(
                labelText: 'Département',
                prefixIcon: Icon(Icons.map_outlined),
              ),
              items: _departments
                  .map((d) => DropdownMenuItem(value: d, child: Text(d)))
                  .toList(),
              onChanged: (v) => setState(() => _dept = v!),
            ),
            const SizedBox(height: 14),
            // City (auto-filled from Places, still editable)
            TextFormField(
              controller: _cityCtrl,
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(
                labelText: 'Ville / Commune',
                prefixIcon: Icon(Icons.location_city_outlined),
              ),
              validator: (v) => v?.trim().isEmpty == true ? 'Champ requis' : null,
            ),
            const SizedBox(height: 14),
            TextFormField(
              controller: _aptCtrl,
              decoration: const InputDecoration(
                labelText: 'Apt, Suite, Étage (optionnel)',
                prefixIcon: Icon(Icons.door_front_door_outlined),
              ),
            ),
            // Show GPS badge when coords are available
            if (_placeLat != null && _placeLng != null) ...[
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
                        'Coordonnées GPS précises enregistrées (${_placeLat!.toStringAsFixed(5)}, ${_placeLng!.toStringAsFixed(5)})',
                        style: const TextStyle(fontSize: 11, color: AppTheme.secondary),
                      ),
                    ),
                  ],
                ),
              ),
            ],
            const SizedBox(height: 24),
            ElevatedButton(
              onPressed: _isSaving ? null : _saveForm,
              style: ElevatedButton.styleFrom(
                minimumSize: const Size(double.infinity, 52),
                backgroundColor: AppTheme.primary,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
              ),
              child: _isSaving
                  ? const SizedBox(
                      height: 20,
                      width: 20,
                      child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2),
                    )
                  : const Text(
                      'Enregistrer l\'adresse',
                      style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
                    ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildConfirmButton() {
    final addresses = context.watch<AuthProvider>().savedAddresses;
    final selected = addresses.where((a) => a.id == _selectedId).firstOrNull;

    return Container(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
      decoration: BoxDecoration(
        color: Colors.white,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.06),
            blurRadius: 12,
            offset: const Offset(0, -3),
          ),
        ],
      ),
      child: SafeArea(
        top: false,
        child: ElevatedButton(
          onPressed: selected != null
              ? () async {
                  Address toReturn = selected;
                  if (!selected.hasCoordinates) {
                    try {
                      final api = await ApiService.getInstance();
                      final coords = await api.geocodeAddress(selected.geocodeQuery);
                      if (coords != null) {
                        toReturn = selected.copyWith(lat: coords.lat, lng: coords.lng);
                        final authProvider = context.read<AuthProvider>();
                        final updated = authProvider.savedAddresses
                            .map((a) => a.id == selected.id ? toReturn : a)
                            .toList();
                        authProvider.saveAddresses(updated);
                      }
                    } catch (_) {}
                  }
                  if (context.mounted) Navigator.pop(context, toReturn);
                }
              : null,
          style: ElevatedButton.styleFrom(
            minimumSize: const Size(double.infinity, 52),
            backgroundColor: AppTheme.primary,
            foregroundColor: Colors.white,
            disabledBackgroundColor: const Color(0xFFE5E7EB),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          ),
          child: const Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text(
                'Utiliser cette adresse',
                style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
              ),
              SizedBox(width: 8),
              Icon(Icons.arrow_forward_rounded, size: 18),
            ],
          ),
        ),
      ),
    );
  }
}
