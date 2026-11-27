import 'dart:io';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import '../../config/theme.dart';
import '../../services/api_service.dart';
import '../../widgets/custom_button.dart';

class CreateStoreWizardScreen extends StatefulWidget {
  const CreateStoreWizardScreen({super.key});

  @override
  State<CreateStoreWizardScreen> createState() =>
      _CreateStoreWizardScreenState();
}

class _CreateStoreWizardScreenState extends State<CreateStoreWizardScreen> {
  int _step = 1; // 1=Bienvenue 2=KYC 3=Contrat 4=Boutique

  // KYC
  File? _idDocFile;
  File? _selfieFile;
  File? _addressProofFile;
  bool _kycSubmitting = false;

  // Contrat
  Map<String, dynamic>? _contractTerms;
  final _signatureController = TextEditingController();
  bool _contractSigning = false;
  bool _contractSigned = false;

  // Boutique
  final _storeNameController = TextEditingController();
  final _storeDescController = TextEditingController();
  String _storeType = 'SELLER';
  bool _creating = false;

  ApiService? _api;

  @override
  void initState() {
    super.initState();
    _initApi();
  }

  Future<void> _initApi() async {
    _api = await ApiService.getInstance();
  }

  @override
  void dispose() {
    _signatureController.dispose();
    _storeNameController.dispose();
    _storeDescController.dispose();
    super.dispose();
  }

  // ── KYC ──────────────────────────────────────────────────────────────────

  Future<File?> _pickImage({bool camera = false}) async {
    final picker = ImagePicker();
    final picked = await picker.pickImage(
      source: camera ? ImageSource.camera : ImageSource.gallery,
      imageQuality: 85,
    );
    if (picked == null) return null;
    return File(picked.path);
  }

  Future<String?> _uploadFile(File file, String folder) async {
    try {
      final url = await _api!.uploadFile(file, folder: folder);
      return url;
    } catch (e) {
      return null;
    }
  }

  Future<void> _submitKyc() async {
    if (_idDocFile == null || _selfieFile == null || _addressProofFile == null) {
      _showError('Les 3 documents sont obligatoires.');
      return;
    }
    setState(() => _kycSubmitting = true);
    try {
      final idUrl = await _uploadFile(_idDocFile!, 'kyc');
      final selfieUrl = await _uploadFile(_selfieFile!, 'kyc');
      final addressUrl = await _uploadFile(_addressProofFile!, 'kyc');

      if (idUrl == null || selfieUrl == null || addressUrl == null) {
        _showError('Erreur lors de l\'envoi d\'un document.');
        return;
      }

      await _api!.post('/api/kyc/submit', data: {
        'id_document_url': idUrl,
        'selfie_url': selfieUrl,
        'proof_of_address_url': addressUrl,
      });

      final termsRes = await _api!.get('/api/contract/terms');
      setState(() {
        _contractTerms = termsRes;
        _step = 3;
      });
    } catch (e) {
      _showError('Erreur lors de la soumission KYC. Réessayez.');
    } finally {
      if (mounted) setState(() => _kycSubmitting = false);
    }
  }

  // ── Contrat ───────────────────────────────────────────────────────────────

  Future<void> _signContract() async {
    final name = _signatureController.text.trim();
    if (name.length < 2) {
      _showError('Veuillez saisir votre nom complet.');
      return;
    }
    setState(() => _contractSigning = true);
    try {
      await _api!.post('/api/contract/sign', data: {
        'full_name_signature': name,
      });
      setState(() {
        _contractSigned = true;
        _step = 4;
      });
    } catch (e) {
      _showError('Erreur lors de la signature. Réessayez.');
    } finally {
      if (mounted) setState(() => _contractSigning = false);
    }
  }

  // ── Création boutique ─────────────────────────────────────────────────────

  Future<void> _createStore() async {
    final name = _storeNameController.text.trim();
    if (name.isEmpty) {
      _showError('Le nom de la boutique est requis.');
      return;
    }
    setState(() => _creating = true);
    try {
      final slug = name.toLowerCase().replaceAll(' ', '-').replaceAll(RegExp(r'[^\w\-]'), '');
      await _api!.post('/api/stores', data: {
        'name': name,
        'slug': slug,
        'store_type': _storeType,
        'store_category': _storeType == 'ARTISAN' ? 'SERVICE' : 'PRODUCT',
        'description': _storeDescController.text.trim(),
      });
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Boutique créée ! En attente de vérification d\'identité.'),
          backgroundColor: Colors.green,
        ),
      );
      context.go('/profile');
    } catch (e) {
      _showError('Erreur lors de la création de la boutique.');
    } finally {
      if (mounted) setState(() => _creating = false);
    }
  }

  void _showError(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(msg), backgroundColor: AppTheme.error),
    );
  }

  // ── Stepper ───────────────────────────────────────────────────────────────

  Widget _buildStepper() {
    final steps = ['Bienvenue', 'Identité', 'Contrat', 'Boutique'];
    return Row(
      children: List.generate(steps.length, (i) {
        final idx = i + 1;
        final done = idx < _step;
        final active = idx == _step;
        return Expanded(
          child: Row(
            children: [
              Expanded(
                child: Column(
                  children: [
                    Container(
                      width: 28,
                      height: 28,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: done
                            ? Colors.green
                            : active
                                ? AppTheme.primary
                                : Colors.grey.shade200,
                        border: Border.all(
                          color: done
                              ? Colors.green
                              : active
                                  ? AppTheme.primary
                                  : Colors.grey.shade300,
                          width: 2,
                        ),
                      ),
                      child: Center(
                        child: done
                            ? const Icon(Icons.check, size: 14, color: Colors.white)
                            : Text(
                                '$idx',
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.bold,
                                  color: active ? Colors.white : Colors.grey,
                                ),
                              ),
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      steps[i],
                      style: TextStyle(
                        fontSize: 10,
                        color: active
                            ? AppTheme.primary
                            : done
                                ? Colors.green
                                : Colors.grey,
                        fontWeight: active ? FontWeight.bold : FontWeight.normal,
                      ),
                    ),
                  ],
                ),
              ),
              if (i < steps.length - 1)
                Container(
                  height: 2,
                  width: 16,
                  color: idx < _step ? Colors.green : Colors.grey.shade200,
                ),
            ],
          ),
        );
      }),
    );
  }

  // ── Steps ─────────────────────────────────────────────────────────────────

  Widget _buildWelcome() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Center(
          child: Container(
            width: 72,
            height: 72,
            decoration: BoxDecoration(
              color: AppTheme.primary.withValues(alpha: 0.1),
              shape: BoxShape.circle,
            ),
            child: Icon(Icons.storefront_outlined, size: 36, color: AppTheme.primary),
          ),
        ),
        const SizedBox(height: 20),
        Center(
          child: Text(
            'Bienvenue, futur·e vendeur·se OmniCart',
            style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
            textAlign: TextAlign.center,
          ),
        ),
        const SizedBox(height: 8),
        Center(
          child: Text(
            'Avant d\'ouvrir votre boutique, trois étapes courtes nous permettent de vérifier votre identité et de sécuriser votre relation avec OmniCart.',
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: AppTheme.textMuted),
            textAlign: TextAlign.center,
          ),
        ),
        const SizedBox(height: 24),
        ...[
          ('Vérification d\'identité', 'Pièce d\'identité, selfie et justificatif d\'adresse', Icons.shield_outlined),
          ('Signature du contrat vendeur', 'Conditions, commissions et frais d\'abonnement', Icons.draw_outlined),
          ('Configuration de la boutique', 'Nom, description et type de boutique', Icons.store_outlined),
        ].map((item) => Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: AppTheme.primary.withValues(alpha: 0.1),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Icon(item.$3, color: AppTheme.primary, size: 20),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(item.$1, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                        Text(item.$2, style: TextStyle(fontSize: 12, color: AppTheme.textMuted)),
                      ],
                    ),
                  ),
                ],
              ),
            )),
        const SizedBox(height: 8),
        Text(
          'Vous pourrez préparer votre catalogue pendant la vérification d\'identité.',
          style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 24),
        CustomButton(
          label: 'Commencer',
          onPressed: () => setState(() => _step = 2),
        ),
      ],
    );
  }

  Widget _buildKYC() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: Colors.blue.shade50,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: Colors.blue.shade100),
          ),
          child: Text(
            'Pourquoi ces documents ? OmniCart vérifie l\'identité de chaque vendeur pour protéger les acheteurs. Vos documents sont sécurisés et jamais partagés avec des tiers.',
            style: TextStyle(fontSize: 13, color: Colors.blue.shade800),
          ),
        ),
        const SizedBox(height: 20),
        _kycDocPicker('Pièce d\'identité (recto/verso)', 'CIN, passeport ou permis', _idDocFile, false, (f) => setState(() => _idDocFile = f)),
        const SizedBox(height: 16),
        _kycDocPicker('Selfie', 'Photo prise maintenant avec la caméra', _selfieFile, true, (f) => setState(() => _selfieFile = f)),
        const SizedBox(height: 16),
        _kycDocPicker('Justificatif d\'adresse', 'Facture ou attestation officielle récente', _addressProofFile, false, (f) => setState(() => _addressProofFile = f)),
        const SizedBox(height: 24),
        CustomButton(
          label: _kycSubmitting ? 'Envoi en cours...' : 'Soumettre et continuer',
          isLoading: _kycSubmitting,
          onPressed: _idDocFile != null && _selfieFile != null && _addressProofFile != null
              ? _submitKyc
              : null,
        ),
      ],
    );
  }

  Widget _kycDocPicker(String label, String hint, File? file, bool cameraOnly, Function(File) onPick) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
        const SizedBox(height: 2),
        Text(hint, style: TextStyle(fontSize: 12, color: AppTheme.textMuted)),
        const SizedBox(height: 6),
        GestureDetector(
          onTap: () async {
            final f = await _pickImage(camera: cameraOnly);
            if (f != null) onPick(f);
          },
          child: Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(vertical: 20),
            decoration: BoxDecoration(
              border: Border.all(
                color: file != null ? Colors.green : Colors.grey.shade300,
                style: BorderStyle.solid,
                width: file != null ? 2 : 1,
              ),
              borderRadius: BorderRadius.circular(8),
              color: file != null ? Colors.green.shade50 : Colors.grey.shade50,
            ),
            child: file != null
                ? Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      const Icon(Icons.check_circle, color: Colors.green, size: 20),
                      const SizedBox(width: 8),
                      Text('Document sélectionné', style: TextStyle(color: Colors.green.shade700, fontWeight: FontWeight.w500)),
                    ],
                  )
                : Column(
                    children: [
                      Icon(cameraOnly ? Icons.camera_alt_outlined : Icons.upload_file_outlined, color: Colors.grey, size: 28),
                      const SizedBox(height: 4),
                      Text(cameraOnly ? 'Ouvrir la caméra' : 'Sélectionner un fichier', style: const TextStyle(color: Colors.grey, fontSize: 13)),
                    ],
                  ),
          ),
        ),
      ],
    );
  }

  Widget _buildContract() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            border: Border.all(color: Colors.grey.shade200),
            borderRadius: BorderRadius.circular(8),
            color: Colors.grey.shade50,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Contrat Vendeur/Artisan OmniCart', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
              const SizedBox(height: 12),
              if (_contractTerms != null) ...[
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.orange.shade50,
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(color: Colors.orange.shade200),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Commission OmniCart : ${_contractTerms!['commission_rate_percent']}% sur chaque vente', style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
                      const SizedBox(height: 4),
                      Text('Frais d\'abonnement annuel : ${_contractTerms!['subscription_fee_htg']} HTG', style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
                      const SizedBox(height: 4),
                      Text('Palier gratuit : ${_contractTerms!['subscription_free_products']} produit sans abonnement', style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
              ],
              Text(
                'En signant ce contrat, vous acceptez les conditions de vente, les taux de commission et les frais d\'abonnement en vigueur. La politique des produits interdits s\'applique à tous vos articles.',
                style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
              ),
            ],
          ),
        ),
        const SizedBox(height: 20),
        const Text('Saisissez votre nom complet pour signer', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
        const SizedBox(height: 4),
        Text(
          'Cette saisie vaut signature électronique et sera enregistrée.',
          style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
        ),
        const SizedBox(height: 8),
        TextFormField(
          controller: _signatureController,
          enabled: !_contractSigned,
          decoration: const InputDecoration(
            hintText: 'Jean Dupont',
            prefixIcon: Icon(Icons.draw_outlined),
          ),
        ),
        const SizedBox(height: 20),
        if (!_contractSigned)
          CustomButton(
            label: _contractSigning ? 'Signature...' : 'Signer le contrat et continuer',
            isLoading: _contractSigning,
            onPressed: _signatureController.text.trim().length >= 2 ? _signContract : null,
          )
        else
          Row(
            children: [
              const Icon(Icons.check_circle, color: Colors.green),
              const SizedBox(width: 8),
              const Expanded(child: Text('Contrat signé — configurez votre boutique.', style: TextStyle(color: Colors.green, fontWeight: FontWeight.w500))),
            ],
          ),
      ],
    );
  }

  Widget _buildStoreInfo() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Informations de la boutique', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
        const SizedBox(height: 16),
        TextFormField(
          controller: _storeNameController,
          decoration: const InputDecoration(
            labelText: 'Nom de la boutique *',
            prefixIcon: Icon(Icons.store_outlined),
            hintText: 'Ma Boutique',
          ),
        ),
        const SizedBox(height: 16),
        DropdownButtonFormField<String>(
          value: _storeType,
          decoration: const InputDecoration(labelText: 'Type de boutique', prefixIcon: Icon(Icons.category_outlined)),
          items: const [
            DropdownMenuItem(value: 'SELLER', child: Text('Vendeur')),
            DropdownMenuItem(value: 'SUPPLIER', child: Text('Fournisseur / Grossiste')),
            DropdownMenuItem(value: 'ARTISAN', child: Text('Artisan / Prestataire de service')),
          ],
          onChanged: (v) => setState(() => _storeType = v ?? 'SELLER'),
        ),
        const SizedBox(height: 16),
        TextFormField(
          controller: _storeDescController,
          maxLines: 3,
          decoration: const InputDecoration(
            labelText: 'Description (optionnel)',
            prefixIcon: Icon(Icons.description_outlined),
            alignLabelWithHint: true,
          ),
        ),
        const SizedBox(height: 24),
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: Colors.blue.shade50,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Text(
            'Votre boutique sera créée en mode brouillon. Elle deviendra publique une fois votre identité vérifiée par notre équipe.',
            style: TextStyle(fontSize: 12, color: Colors.blue.shade800),
          ),
        ),
        const SizedBox(height: 20),
        CustomButton(
          label: _creating ? 'Création...' : 'Créer ma boutique',
          isLoading: _creating,
          onPressed: _storeNameController.text.trim().isNotEmpty ? _createStore : null,
        ),
      ],
    );
  }

  // ── Build ─────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: const Text('Créer une boutique'),
        leading: _step > 1 && _step <= 2
            ? BackButton(onPressed: () => setState(() => _step--))
            : BackButton(onPressed: () => context.pop()),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _buildStepper(),
              const SizedBox(height: 24),
              AnimatedSwitcher(
                duration: const Duration(milliseconds: 200),
                child: KeyedSubtree(
                  key: ValueKey(_step),
                  child: _step == 1
                      ? _buildWelcome()
                      : _step == 2
                          ? _buildKYC()
                          : _step == 3
                              ? _buildContract()
                              : _buildStoreInfo(),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
