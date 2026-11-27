String formatPrice(double price) {
  // Show 2 decimal places only when there are cents (e.g. 233.90 G, not 234 G)
  final str = price == price.floorToDouble()
      ? price.toStringAsFixed(0)
      : price.toStringAsFixed(2);
  final formatted = str.replaceAllMapped(
    RegExp(r'(\d{1,3})(?=(\d{3})+(?!\d))'),
    (match) => '${match[1]},',
  );
  return '$formatted G';
}
