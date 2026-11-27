import 'dart:async';
import 'package:flutter/material.dart';
import '../config/theme.dart';
import '../services/api_service.dart';

/// Address search field backed by Google Places Autocomplete (with details
/// lookup), used to capture precise GPS coordinates when saving an address.
/// Shared between the checkout address sheet and the profile address book so
/// both flows behave identically.
class GooglePlacesField extends StatefulWidget {
  final TextEditingController controller;
  final String? Function(String?)? validator;
  final void Function({
    required String street,
    required String city,
    required String department,
    required double lat,
    required double lng,
  })? onPlaceSelected;

  const GooglePlacesField({
    super.key,
    required this.controller,
    this.validator,
    this.onPlaceSelected,
  });

  @override
  State<GooglePlacesField> createState() => _GooglePlacesFieldState();
}

class _GooglePlacesFieldState extends State<GooglePlacesField> {
  static const _haitiDepartments = [
    'Ouest', 'Sud', 'Nord', 'Artibonite', 'Centre',
    'Nord-Ouest', 'Nord-Est', 'Sud-Est', 'Nippes', "Grand'Anse",
  ];

  List<Map<String, dynamic>> _suggestions = [];
  bool _isLoading = false;
  bool _showSuggestions = false;
  Timer? _debounce;

  @override
  void dispose() {
    _debounce?.cancel();
    super.dispose();
  }

  void _onChanged(String value) {
    _debounce?.cancel();
    if (value.trim().length < 3) {
      if (_showSuggestions) {
        setState(() {
          _suggestions = [];
          _showSuggestions = false;
        });
      }
      return;
    }
    _debounce = Timer(const Duration(milliseconds: 400), () => _fetchSuggestions(value.trim()));
  }

  Future<void> _fetchSuggestions(String input) async {
    setState(() => _isLoading = true);
    try {
      final api = await ApiService.getInstance();
      final results = await api.getPlaceSuggestions(input);
      if (mounted) {
        setState(() {
          _suggestions = results;
          _showSuggestions = results.isNotEmpty;
          _isLoading = false;
        });
      }
    } catch (_) {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  Future<void> _selectPlace(Map<String, dynamic> prediction) async {
    final placeId = prediction['place_id'] as String?;
    final structuredMain =
        prediction['structured_formatting']?['main_text'] as String?;
    final description = prediction['description'] as String? ?? '';

    // Fill the field immediately with the main text
    widget.controller.text = structuredMain ?? description;
    setState(() {
      _suggestions = [];
      _showSuggestions = false;
      _isLoading = true;
    });

    if (placeId == null || widget.onPlaceSelected == null) {
      setState(() => _isLoading = false);
      return;
    }

    try {
      final api = await ApiService.getInstance();
      final details = await api.getPlaceDetails(placeId);
      if (details == null) {
        setState(() => _isLoading = false);
        return;
      }

      final lat =
          (details['geometry']?['location']?['lat'] as num?)?.toDouble();
      final lng =
          (details['geometry']?['location']?['lng'] as num?)?.toDouble();

      // Parse address components
      final components = details['address_components'] as List? ?? [];
      String streetNumber = '';
      String route = '';
      String sublocality = '';
      String locality = '';
      String adminLevel2 = '';
      String adminLevel1 = '';

      for (final comp in components) {
        final types = (comp['types'] as List? ?? []).cast<String>();
        final name = comp['long_name'] as String? ?? '';
        if (types.contains('street_number')) streetNumber = name;
        else if (types.contains('route')) route = name;
        else if (types.contains('sublocality_level_1') || types.contains('sublocality')) sublocality = name;
        else if (types.contains('locality')) locality = name;
        else if (types.contains('administrative_area_level_2')) adminLevel2 = name;
        else if (types.contains('administrative_area_level_1')) adminLevel1 = name;
      }

      // Build street string
      String street = [streetNumber, route].where((s) => s.isNotEmpty).join(' ');
      if (street.isEmpty) street = sublocality;
      if (street.isEmpty) street = structuredMain ?? description;

      String city = locality.isNotEmpty ? locality : adminLevel2;
      String department = adminLevel1;

      // Fallback: Google's data for Haiti is often sparse — parse the
      // suggestion's secondary text (e.g. "Pétion-Ville, Ouest, Haïti")
      // when address_components didn't yield a city/department.
      if (city.isEmpty || department.isEmpty) {
        final secondary = prediction['structured_formatting']?['secondary_text']
                as String? ??
            '';
        final parts = secondary
            .split(',')
            .map((p) => p.trim())
            .where((p) => p.isNotEmpty)
            .where((p) => !RegExp(r'^ha[iï]ti$', caseSensitive: false).hasMatch(p))
            .toList();
        if (department.isEmpty && parts.isNotEmpty) {
          for (final p in parts) {
            final normalized = p.replaceAll('Grand-Anse', "Grand'Anse");
            final match = _haitiDepartments.firstWhere(
              (d) => d.toLowerCase() == normalized.toLowerCase(),
              orElse: () => '',
            );
            if (match.isNotEmpty) {
              department = match;
              break;
            }
          }
        }
        if (city.isEmpty && parts.isNotEmpty) {
          // The first segment that isn't the matched department is the city.
          city = parts.firstWhere((p) => p != department, orElse: () => parts.first);
        }
      }

      // Update controller with precise street
      if (street.isNotEmpty) widget.controller.text = street;

      if (lat != null && lng != null) {
        widget.onPlaceSelected?.call(
          street: street,
          city: city,
          department: department,
          lat: lat,
          lng: lng,
        );
      }
    } catch (_) {}

    if (mounted) setState(() => _isLoading = false);
  }

  void _clearSuggestions() {
    if (_showSuggestions) setState(() => _showSuggestions = false);
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        TextFormField(
          controller: widget.controller,
          onChanged: _onChanged,
          onTapOutside: (_) => _clearSuggestions(),
          maxLines: 1,
          decoration: InputDecoration(
            labelText: 'Adresse exacte',
            hintText: 'Tapez votre rue, quartier…',
            prefixIcon: const Icon(Icons.search_rounded),
            suffixIcon: _isLoading
                ? const Padding(
                    padding: EdgeInsets.all(14),
                    child: SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    ),
                  )
                : Tooltip(
                    message: 'Recherche Google Maps',
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Image.network(
                        'https://maps.gstatic.com/mapfiles/api-3/images/powered-by-google-on-white3_hdpi.png',
                        height: 16,
                        errorBuilder: (_, __, ___) => const Icon(
                          Icons.map_outlined,
                          size: 18,
                          color: AppTheme.textMuted,
                        ),
                      ),
                    ),
                  ),
          ),
          validator: widget.validator,
        ),
        if (_showSuggestions && _suggestions.isNotEmpty)
          Container(
            margin: const EdgeInsets.only(top: 4),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: const Color(0xFFE5E7EB)),
              boxShadow: const [
                BoxShadow(
                  color: Color(0x14000000),
                  blurRadius: 10,
                  offset: Offset(0, 4),
                ),
              ],
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                ..._suggestions.asMap().entries.map((entry) {
                  final i = entry.key;
                  final p = entry.value;
                  final main = p['structured_formatting']?['main_text'] as String?
                      ?? p['description'] as String? ?? '';
                  final secondary =
                      p['structured_formatting']?['secondary_text'] as String? ?? '';
                  return Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (i > 0)
                        const Divider(height: 1, indent: 40),
                      InkWell(
                        onTap: () => _selectPlace(p),
                        borderRadius: i == 0
                            ? const BorderRadius.vertical(top: Radius.circular(12))
                            : i == _suggestions.length - 1
                                ? const BorderRadius.vertical(bottom: Radius.circular(12))
                                : BorderRadius.zero,
                        child: Padding(
                          padding: const EdgeInsets.symmetric(
                              horizontal: 14, vertical: 12),
                          child: Row(
                            children: [
                              Container(
                                width: 32,
                                height: 32,
                                decoration: BoxDecoration(
                                  color: AppTheme.primary.withValues(alpha: 0.08),
                                  borderRadius: BorderRadius.circular(8),
                                ),
                                child: const Icon(
                                  Icons.location_on_rounded,
                                  size: 16,
                                  color: AppTheme.primary,
                                ),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      main,
                                      style: const TextStyle(
                                        fontWeight: FontWeight.w600,
                                        fontSize: 13,
                                      ),
                                    ),
                                    if (secondary.isNotEmpty)
                                      Text(
                                        secondary,
                                        style: const TextStyle(
                                          fontSize: 11,
                                          color: AppTheme.textMuted,
                                        ),
                                      ),
                                  ],
                                ),
                              ),
                              const Icon(
                                Icons.north_west_rounded,
                                size: 14,
                                color: AppTheme.textMuted,
                              ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  );
                }),
                // "Powered by Google" attribution (required by Google's TOS)
                Container(
                  alignment: Alignment.centerRight,
                  padding: const EdgeInsets.fromLTRB(0, 6, 12, 8),
                  child: Image.network(
                    'https://maps.gstatic.com/mapfiles/api-3/images/powered-by-google-on-white3_hdpi.png',
                    height: 14,
                    errorBuilder: (_, __, ___) => const Text(
                      'Powered by Google',
                      style: TextStyle(fontSize: 9, color: AppTheme.textMuted),
                    ),
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }
}
