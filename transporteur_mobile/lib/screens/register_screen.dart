import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import '../config.dart';
import 'login_screen.dart';

const _navy   = Color(0xFF0F0C29);
const _indigo = Color(0xFF1A237E);
const _orange = Color(0xFFFF7700);

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});
  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _formKey      = GlobalKey<FormState>();
  final _firstNameCtl = TextEditingController();
  final _lastNameCtl  = TextEditingController();
  final _emailCtl     = TextEditingController();
  final _phoneCtl     = TextEditingController();
  final _companyCtl   = TextEditingController();
  final _zoneCtl      = TextEditingController();
  final _passCtl      = TextEditingController();
  final _confirmCtl   = TextEditingController();

  bool    _loading     = false;
  bool    _obscurePass = true;
  bool    _obscureConf = true;
  String? _error;
  String? _success;

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    if (_passCtl.text != _confirmCtl.text) {
      setState(() => _error = 'Les mots de passe ne correspondent pas.');
      return;
    }
    setState(() { _loading = true; _error = null; _success = null; });
    try {
      final res = await http.post(
        Uri.parse('$kBaseUrl/api/auth/register'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'email':         _emailCtl.text.trim(),
          'password':      _passCtl.text,
          'first_name':    _firstNameCtl.text.trim(),
          'last_name':     _lastNameCtl.text.trim(),
          'phone':         _phoneCtl.text.trim(),
          'company_name':  _companyCtl.text.trim(),
          'coverage_zone': _zoneCtl.text.trim(),
          'roles':         ['livreur'],
        }),
      );
      if (!mounted) return;
      if (res.statusCode == 200 || res.statusCode == 201) {
        setState(() => _success =
            'Compte créé ! En attente de validation par un administrateur.');
      } else {
        final body = jsonDecode(res.body);
        setState(() => _error = body['detail'] ?? 'Erreur lors de l\'inscription');
      }
    } catch (e) {
      if (mounted) setState(() => _error = 'Impossible de joindre le serveur.');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  void dispose() {
    _firstNameCtl.dispose(); _lastNameCtl.dispose();
    _emailCtl.dispose();     _phoneCtl.dispose();
    _companyCtl.dispose();   _zoneCtl.dispose();
    _passCtl.dispose();      _confirmCtl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: _navy,
      body: Stack(
        children: [
          // Décos
          Positioned(top: -60, right: -50,
              child: _decor(200, _indigo.withValues(alpha: 0.45))),
          Positioned(top: 120, left: -30,
              child: _decor(80, _orange.withValues(alpha: 0.1))),

          SafeArea(
            child: Column(
              children: [
                // ── Header ─────────────────────────────────────────────────
                Padding(
                  padding: const EdgeInsets.fromLTRB(20, 16, 20, 0),
                  child: Row(children: [
                    GestureDetector(
                      onTap: () => Navigator.pop(context),
                      child: Container(
                        width: 40, height: 40,
                        decoration: BoxDecoration(
                          color: Colors.white.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: const Icon(Icons.arrow_back_ios_new_rounded,
                            size: 18, color: Colors.white),
                      ),
                    ),
                    const SizedBox(width: 16),
                    const Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('Créer un compte',
                            style: TextStyle(
                                fontSize: 20, fontWeight: FontWeight.bold,
                                color: Colors.white)),
                        Text('Rejoignez l\'équipe Sure More',
                            style: TextStyle(
                                fontSize: 12, color: Color(0xFF9999AA))),
                      ],
                    ),
                  ]),
                ),

                const SizedBox(height: 20),

                // ── Formulaire ─────────────────────────────────────────────
                Expanded(
                  child: Container(
                    decoration: const BoxDecoration(
                      color: Colors.white,
                      borderRadius:
                          BorderRadius.vertical(top: Radius.circular(32)),
                    ),
                    child: SingleChildScrollView(
                      padding: const EdgeInsets.fromLTRB(24, 32, 24, 32),
                      child: Form(
                        key: _formKey,
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            // Succès
                            if (_success != null) ...[
                              _Banner(
                                message: _success!,
                                color: Colors.green.shade700,
                                bg: Colors.green.shade50,
                                border: Colors.green.shade200,
                                icon: Icons.check_circle_outline,
                              ),
                              const SizedBox(height: 20),
                              SizedBox(
                                width: double.infinity,
                                height: 50,
                                child: OutlinedButton(
                                  onPressed: () => Navigator.of(context)
                                      .pushReplacement(MaterialPageRoute(
                                          builder: (_) => const LoginScreen())),
                                  style: OutlinedButton.styleFrom(
                                    side: const BorderSide(color: _orange),
                                    shape: RoundedRectangleBorder(
                                        borderRadius: BorderRadius.circular(12)),
                                  ),
                                  child: const Text('Se connecter',
                                      style: TextStyle(
                                          color: _orange,
                                          fontWeight: FontWeight.bold)),
                                ),
                              ),
                            ] else ...[
                              // Erreur
                              if (_error != null) ...[
                                _Banner(
                                  message: _error!,
                                  color: Colors.red.shade700,
                                  bg: Colors.red.shade50,
                                  border: Colors.red.shade200,
                                  icon: Icons.error_outline,
                                ),
                                const SizedBox(height: 20),
                              ],

                              // Section : Identité
                              _SectionTitle('Identité'),
                              const SizedBox(height: 12),
                              Row(children: [
                                Expanded(child: _Field(
                                  controller: _firstNameCtl,
                                  label: 'Prénom',
                                  hint: 'Jean',
                                  icon: Icons.person_outline,
                                  validator: (v) =>
                                      (v == null || v.isEmpty) ? 'Requis' : null,
                                )),
                                const SizedBox(width: 12),
                                Expanded(child: _Field(
                                  controller: _lastNameCtl,
                                  label: 'Nom',
                                  hint: 'Pierre',
                                  icon: Icons.person_outline,
                                  validator: (v) =>
                                      (v == null || v.isEmpty) ? 'Requis' : null,
                                )),
                              ]),
                              const SizedBox(height: 14),

                              // Section : Contact
                              _SectionTitle('Contact'),
                              const SizedBox(height: 12),
                              _Field(
                                controller: _emailCtl,
                                label: 'Email',
                                hint: 'jean@example.com',
                                icon: Icons.email_outlined,
                                type: TextInputType.emailAddress,
                                validator: (v) =>
                                    (v == null || !v.contains('@'))
                                        ? 'Email invalide' : null,
                              ),
                              const SizedBox(height: 14),
                              _PhoneField(controller: _phoneCtl),
                              const SizedBox(height: 14),

                              // Section : Profil livreur
                              _SectionTitle('Profil livreur'),
                              const SizedBox(height: 12),
                              _Field(
                                controller: _companyCtl,
                                label: 'Entreprise (optionnel)',
                                hint: 'Livraison Express Haiti',
                                icon: Icons.business_outlined,
                              ),
                              const SizedBox(height: 14),
                              _Field(
                                controller: _zoneCtl,
                                label: 'Zone de couverture',
                                hint: 'Pétion-Ville, Delmas…',
                                icon: Icons.map_outlined,
                              ),
                              const SizedBox(height: 14),

                              // Section : Sécurité
                              _SectionTitle('Sécurité'),
                              const SizedBox(height: 12),
                              _Field(
                                controller: _passCtl,
                                label: 'Mot de passe',
                                hint: '••••••••',
                                icon: Icons.lock_outline,
                                obscure: _obscurePass,
                                suffix: GestureDetector(
                                  onTap: () => setState(
                                      () => _obscurePass = !_obscurePass),
                                  child: Icon(
                                    _obscurePass
                                        ? Icons.visibility_off_outlined
                                        : Icons.visibility_outlined,
                                    size: 20, color: Colors.grey,
                                  ),
                                ),
                                validator: (v) =>
                                    (v == null || v.length < 6)
                                        ? '6 caractères minimum' : null,
                              ),
                              const SizedBox(height: 14),
                              _Field(
                                controller: _confirmCtl,
                                label: 'Confirmer le mot de passe',
                                hint: '••••••••',
                                icon: Icons.lock_outline,
                                obscure: _obscureConf,
                                suffix: GestureDetector(
                                  onTap: () => setState(
                                      () => _obscureConf = !_obscureConf),
                                  child: Icon(
                                    _obscureConf
                                        ? Icons.visibility_off_outlined
                                        : Icons.visibility_outlined,
                                    size: 20, color: Colors.grey,
                                  ),
                                ),
                                validator: (v) =>
                                    (v == null || v.isEmpty) ? 'Requis' : null,
                              ),

                              const SizedBox(height: 32),

                              // Bouton
                              SizedBox(
                                width: double.infinity,
                                height: 52,
                                child: ElevatedButton(
                                  onPressed: _loading ? null : _submit,
                                  style: ElevatedButton.styleFrom(
                                    backgroundColor: _orange,
                                    foregroundColor: Colors.white,
                                    disabledBackgroundColor:
                                        _orange.withValues(alpha: 0.5),
                                    elevation: 0,
                                    shape: RoundedRectangleBorder(
                                        borderRadius: BorderRadius.circular(14)),
                                  ),
                                  child: _loading
                                      ? const SizedBox(
                                          width: 22, height: 22,
                                          child: CircularProgressIndicator(
                                              color: Colors.white,
                                              strokeWidth: 2.5))
                                      : const Text('Créer mon compte',
                                          style: TextStyle(
                                              fontSize: 16,
                                              fontWeight: FontWeight.bold)),
                                ),
                              ),

                              const SizedBox(height: 20),
                              Center(
                                child: GestureDetector(
                                  onTap: () => Navigator.pop(context),
                                  child: const Text(
                                    'Déjà inscrit ? Se connecter',
                                    style: TextStyle(
                                        fontSize: 14, color: _orange,
                                        fontWeight: FontWeight.w600),
                                  ),
                                ),
                              ),
                            ],
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _decor(double size, Color color) => Container(
        width: size, height: size,
        decoration: BoxDecoration(color: color, shape: BoxShape.circle),
      );
}

// ── Widgets partagés ──────────────────────────────────────────────────────────

class _SectionTitle extends StatelessWidget {
  final String title;
  const _SectionTitle(this.title);
  @override
  Widget build(BuildContext context) => Row(children: [
        Container(width: 3, height: 14,
            decoration: BoxDecoration(
              color: _orange, borderRadius: BorderRadius.circular(2))),
        const SizedBox(width: 8),
        Text(title,
            style: const TextStyle(
                fontSize: 13, fontWeight: FontWeight.bold,
                color: _navy, letterSpacing: 0.3)),
      ]);
}

class _Banner extends StatelessWidget {
  final String message;
  final Color color, bg, border;
  final IconData icon;
  const _Banner({
    required this.message, required this.color,
    required this.bg, required this.border, required this.icon,
  });
  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: bg, borderRadius: BorderRadius.circular(12),
          border: Border.all(color: border),
        ),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(icon, size: 18, color: color),
          const SizedBox(width: 10),
          Expanded(child: Text(message,
              style: TextStyle(fontSize: 13, color: color))),
        ]),
      );
}

class _Field extends StatelessWidget {
  final TextEditingController controller;
  final String label, hint;
  final IconData icon;
  final bool obscure;
  final Widget? suffix;
  final TextInputType type;
  final String? Function(String?)? validator;

  const _Field({
    required this.controller, required this.label,
    required this.hint, required this.icon,
    this.obscure = false, this.suffix,
    this.type = TextInputType.text, this.validator,
  });

  @override
  Widget build(BuildContext context) =>
      Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(label,
            style: const TextStyle(
                fontSize: 12, fontWeight: FontWeight.w600,
                color: Color(0xFF555566))),
        const SizedBox(height: 6),
        TextFormField(
          controller: controller,
          obscureText: obscure,
          keyboardType: type,
          validator: validator,
          style: const TextStyle(fontSize: 15, color: _navy),
          decoration: InputDecoration(
            hintText: hint,
            hintStyle:
                TextStyle(color: Colors.grey.shade400, fontSize: 14),
            prefixIcon: Icon(icon, size: 19, color: Colors.grey.shade400),
            suffixIcon: suffix,
            filled: true,
            fillColor: const Color(0xFFF7F8FA),
            contentPadding:
                const EdgeInsets.symmetric(horizontal: 16, vertical: 13),
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: BorderSide.none,
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: const BorderSide(color: _orange, width: 1.5),
            ),
            errorBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: const BorderSide(color: Colors.red, width: 1),
            ),
            focusedErrorBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: const BorderSide(color: Colors.red, width: 1.5),
            ),
          ),
        ),
      ]);
}

class _PhoneField extends StatefulWidget {
  final TextEditingController controller;
  const _PhoneField({required this.controller});
  @override
  State<_PhoneField> createState() => _PhoneFieldState();
}

class _PhoneFieldState extends State<_PhoneField> {
  String _prefix = '+509';
  static const _prefixes = ['+509', '+1', '+33', '+1-868'];

  @override
  Widget build(BuildContext context) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('Téléphone',
              style: TextStyle(
                  fontSize: 12, fontWeight: FontWeight.w600,
                  color: Color(0xFF555566))),
          const SizedBox(height: 6),
          Row(children: [
            // Sélecteur indicatif
            GestureDetector(
              onTap: () => showModalBottomSheet<String>(
                context: context,
                shape: const RoundedRectangleBorder(
                    borderRadius:
                        BorderRadius.vertical(top: Radius.circular(20))),
                builder: (_) => Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Padding(
                      padding: EdgeInsets.symmetric(vertical: 16),
                      child: Text('Indicatif',
                          style: TextStyle(
                              fontWeight: FontWeight.bold, fontSize: 16)),
                    ),
                    ..._prefixes.map((p) => ListTile(
                          leading: const Text('🇭🇹', style: TextStyle(fontSize: 22)),
                          title: Text(p),
                          onTap: () {
                            setState(() => _prefix = p);
                            Navigator.pop(context);
                          },
                        )),
                    const SizedBox(height: 16),
                  ],
                ),
              ),
              child: Container(
                height: 48,
                padding: const EdgeInsets.symmetric(horizontal: 12),
                decoration: BoxDecoration(
                  color: const Color(0xFFF7F8FA),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Row(children: [
                  const Text('🇭🇹', style: TextStyle(fontSize: 18)),
                  const SizedBox(width: 6),
                  Text(_prefix,
                      style: const TextStyle(
                          fontSize: 14, color: _navy,
                          fontWeight: FontWeight.w600)),
                  const SizedBox(width: 4),
                  const Icon(Icons.expand_more, size: 16, color: Colors.grey),
                ]),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: TextFormField(
                controller: widget.controller,
                keyboardType: TextInputType.phone,
                style: const TextStyle(fontSize: 15, color: _navy),
                decoration: InputDecoration(
                  hintText: '3700-0001',
                  hintStyle:
                      TextStyle(color: Colors.grey.shade400, fontSize: 14),
                  filled: true,
                  fillColor: const Color(0xFFF7F8FA),
                  contentPadding: const EdgeInsets.symmetric(
                      horizontal: 16, vertical: 13),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: BorderSide.none,
                  ),
                  focusedBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: _orange, width: 1.5),
                  ),
                ),
              ),
            ),
          ]),
        ],
      );
}
