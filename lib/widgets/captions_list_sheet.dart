import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

class CaptionsListSheet extends StatelessWidget {
  final List<String> captions;
  final void Function(String) onCopy;
  const CaptionsListSheet({super.key, required this.captions, required this.onCopy});

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.only(
          left: 20,
          right: 20,
          bottom: MediaQuery.of(context).viewInsets.bottom + 24,
          top: 16,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('AI Captions', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
            const SizedBox(height: 12),
            ...captions.map((c) => _CaptionTile(caption: c, onCopy: onCopy)).toList(),
          ],
        ),
      ),
    );
  }
}

class _CaptionTile extends StatelessWidget {
  final String caption;
  final void Function(String) onCopy;
  const _CaptionTile({required this.caption, required this.onCopy});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(color: Colors.black.withOpacity(0.06), blurRadius: 16, offset: const Offset(0, 8)),
        ],
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(child: Text(caption, style: const TextStyle(fontSize: 15))),
          const SizedBox(width: 12),
          IconButton(
            onPressed: () async {
              await Clipboard.setData(ClipboardData(text: caption));
              onCopy(caption);
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Caption copied')));
              }
            },
            icon: const Icon(Icons.copy_rounded),
            tooltip: 'Copy',
          )
        ],
      ),
    );
  }
}


