import 'package:flutter/material.dart';
import '../config/theme.dart';

enum ButtonVariant { primary, secondary, outlined, text, danger }

class CustomButton extends StatelessWidget {
  final String label;
  final VoidCallback? onPressed;
  final bool isLoading;
  final ButtonVariant variant;
  final IconData? icon;
  final double? width;
  final double height;
  final double? fontSize;
  final bool iconTrailing;

  const CustomButton({
    super.key,
    required this.label,
    this.onPressed,
    this.isLoading = false,
    this.variant = ButtonVariant.primary,
    this.icon,
    this.width,
    this.height = 52,
    this.fontSize,
    this.iconTrailing = false,
  });

  @override
  Widget build(BuildContext context) {
    Widget content = isLoading
        ? SizedBox(
            height: 22,
            width: 22,
            child: CircularProgressIndicator(
              strokeWidth: 2.5,
              color: _getForegroundColor(),
            ),
          )
        : _buildLabel();

    final buttonStyle = _buildStyle();

    return SizedBox(
      width: width ?? double.infinity,
      height: height,
      child: variant == ButtonVariant.outlined
          ? OutlinedButton(
              onPressed: isLoading ? null : onPressed,
              style: buttonStyle,
              child: content,
            )
          : variant == ButtonVariant.text
              ? TextButton(
                  onPressed: isLoading ? null : onPressed,
                  style: buttonStyle,
                  child: content,
                )
              : ElevatedButton(
                  onPressed: isLoading ? null : onPressed,
                  style: buttonStyle,
                  child: content,
                ),
    );
  }

  Widget _buildLabel() {
    final text = Text(
      label,
      style: TextStyle(
        fontSize: fontSize ?? 15,
        fontWeight: FontWeight.w600,
        color: _getForegroundColor(),
      ),
    );

    if (icon == null) return text;

    final iconWidget = Icon(icon, size: 18, color: _getForegroundColor());

    return Row(
      mainAxisSize: MainAxisSize.min,
      mainAxisAlignment: MainAxisAlignment.center,
      children: iconTrailing
          ? [text, const SizedBox(width: 8), iconWidget]
          : [iconWidget, const SizedBox(width: 8), text],
    );
  }

  Color _getForegroundColor() {
    switch (variant) {
      case ButtonVariant.primary:
        return Colors.white;
      case ButtonVariant.secondary:
        return Colors.white;
      case ButtonVariant.outlined:
        return AppTheme.primary;
      case ButtonVariant.text:
        return AppTheme.primary;
      case ButtonVariant.danger:
        return Colors.white;
    }
  }

  ButtonStyle _buildStyle() {
    Color bg;
    switch (variant) {
      case ButtonVariant.primary:
        bg = AppTheme.primary;
        break;
      case ButtonVariant.secondary:
        bg = AppTheme.secondary;
        break;
      case ButtonVariant.danger:
        bg = AppTheme.error;
        break;
      default:
        bg = Colors.transparent;
    }

    if (variant == ButtonVariant.outlined) {
      return OutlinedButton.styleFrom(
        foregroundColor: AppTheme.primary,
        side: const BorderSide(color: AppTheme.primary, width: 1.5),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      );
    }

    if (variant == ButtonVariant.text) {
      return TextButton.styleFrom(
        foregroundColor: AppTheme.primary,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      );
    }

    return ElevatedButton.styleFrom(
      backgroundColor: bg,
      foregroundColor: _getForegroundColor(),
      elevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
    );
  }
}
