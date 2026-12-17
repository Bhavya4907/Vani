import 'dart:async';

import 'package:flutter/material.dart';

import 'recorder.dart';

/// Big round mic button with a live level ring and elapsed timer.
class MicButton extends StatefulWidget {
  final bool recording;
  final bool busy;
  final Recorder recorder;
  final VoidCallback? onPressed;

  const MicButton({
    super.key,
    required this.recording,
    required this.recorder,
    this.busy = false,
    this.onPressed,
  });

  @override
  State<MicButton> createState() => _MicButtonState();
}

class _MicButtonState extends State<MicButton> {
  Timer? _timer;
  double _level = 0;
  int _ms = 0;

  @override
  void didUpdateWidget(MicButton old) {
    super.didUpdateWidget(old);
    if (widget.recording && !old.recording) {
      _ms = 0;
      _timer = Timer.periodic(const Duration(milliseconds: 100), (_) async {
        final l = await widget.recorder.level();
        if (mounted) setState(() { _level = l; _ms += 100; });
      });
    } else if (!widget.recording && old.recording) {
      _timer?.cancel();
      setState(() => _level = 0);
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final color = widget.recording ? scheme.error : scheme.primary;
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        AnimatedContainer(
          duration: const Duration(milliseconds: 100),
          padding: EdgeInsets.all(6 + 18 * _level),
          decoration: BoxDecoration(shape: BoxShape.circle, color: color.withValues(alpha: 0.18)),
          child: SizedBox(
            width: 96,
            height: 96,
            child: FilledButton(
              style: FilledButton.styleFrom(shape: const CircleBorder(), backgroundColor: color),
              onPressed: widget.busy ? null : widget.onPressed,
              child: widget.busy
                  ? const SizedBox(width: 32, height: 32, child: CircularProgressIndicator(strokeWidth: 3))
                  : Icon(widget.recording ? Icons.stop_rounded : Icons.mic_rounded, size: 44),
            ),
          ),
        ),
        const SizedBox(height: 8),
        Text(
          widget.busy
              ? 'Processing…'
              : widget.recording
                  ? 'Recording ${(_ms / 1000).toStringAsFixed(1)}s — tap to stop'
                  : 'Tap to record',
          style: Theme.of(context).textTheme.bodyMedium,
        ),
      ],
    );
  }
}

class StatusBanner extends StatelessWidget {
  final bool ok;
  final String title;
  final List<String> details;

  const StatusBanner({super.key, required this.ok, required this.title, this.details = const []});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Card(
      color: ok ? Colors.green.withValues(alpha: 0.15) : scheme.errorContainer,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(children: [
              Icon(ok ? Icons.check_circle : Icons.error, color: ok ? Colors.green : scheme.error),
              const SizedBox(width: 8),
              Expanded(child: Text(title, style: Theme.of(context).textTheme.titleMedium)),
            ]),
            for (final d in details) Padding(padding: const EdgeInsets.only(top: 6), child: Text(d)),
          ],
        ),
      ),
    );
  }
}

void showError(BuildContext context, Object e) {
  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e')));
}
