import 'address.dart';
import 'cart.dart';
import 'delivery_option.dart';

class CheckoutData {
  final Address address;
  final List<CartItem> items;
  final Map<String, DeliverySelection> shippingByStore;
  final double subtotal;
  final double shippingTotal;
  final double total;

  CheckoutData({
    required this.address,
    required this.items,
    required this.shippingByStore,
    required this.subtotal,
    required this.shippingTotal,
    required this.total,
  });

  Map<String, dynamic> toOrderPayload(String paymentMethod) {
    return {
      'items': items.map((item) => {
        'product_id': item.productId,
        'quantity': item.quantity,
        'delivery_mode': shippingByStore[item.storeId]?.type ?? 'STORE_DELIVERY',
      }).toList(),
      'shipping_address': {
        'name': address.recipientName,
        'address': address.street + (address.aptSuite != null ? ', ${address.aptSuite}' : ''),
        'city': address.city,
        'department': address.department,
        'phone': address.phone,
        'label': address.label,
      },
      'payment_method': paymentMethod,
      'shipping_info': Map.fromEntries(
        shippingByStore.entries.map(
          (e) => MapEntry(e.key, e.value.toShippingInfo()),
        ),
      ),
    };
  }
}
