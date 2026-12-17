import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../api.dart';
import '../recorder.dart';
import '../widgets.dart';

class _Line {
  final double start;
  final String speaker;
  final String text;
  final String emoji;
  _Line(this.start, this.speaker, this.text, this.emoji);
}

/// Live meeting transcript. Audio is captured in short chunks; each finished
/// chunk is sent to /api/session/process while the next one is recording,
/// so the transcript fills in a few seconds behind the conversation.
class MeetingScreen extends StatefulWidget {
  const MeetingScreen({super.key});

  @override
  State<MeetingScreen> createState() => _MeetingScreenState();
}

class _MeetingScreenState extends State<MeetingScreen> {
  static const _chunk = Duration(seconds: 12);

  final _event = TextEditingController(text: 'Meeting');
  final _rec = Recorder();
  final _scroll = ScrollController();
  final List<_Line> _lines = [];
  final Map<String, int> _talkCount = {};

  bool _live = false;
  Timer? _chunkTimer;
  Timer? _clock;
  DateTime? _chunkStartedAt;
  DateTime? _meetingStartedAt;
  Duration _elapsed = Duration.zero;
  int _pending = 0;
  // Uploads are chained so chunks are appended in order
  Future<void> _queue = Future.value();
  Future<void> _rotation = Future.value();

  @override
  void dispose() {
    _chunkTimer?.cancel();
    _clock?.cancel();
    _rec.dispose();
    _event.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _start() async {
    if (!await _rec.ensurePermission()) {
      if (mounted) showError(context, 'Microphone permission is required');
      return;
    }
    setState(() {
      _lines.clear();
      _talkCount.clear();
      _live = true;
      _meetingStartedAt = DateTime.now();
      _elapsed = Duration.zero;
    });
    _clock = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() => _elapsed = DateTime.now().difference(_meetingStartedAt!));
    });
    await _startChunk();
    _chunkTimer = Timer.periodic(_chunk, (_) => _rotate());
  }

  Future<void> _startChunk() async {
    _chunkStartedAt = DateTime.now();
    await _rec.start('meeting');
  }

  void _rotate() {
    if (!_live) return;
    _rotation = () async {
      final offset = _chunkStartedAt!.difference(_meetingStartedAt!).inMilliseconds / 1000;
      final path = await _rec.stop();
      await _startChunk();
      _enqueue(path, offset);
    }();
  }

  Future<void> _stop() async {
    _chunkTimer?.cancel();
    _clock?.cancel();
    _live = false;
    await _rotation; // let an in-flight chunk swap finish first
    final offset = _chunkStartedAt!.difference(_meetingStartedAt!).inMilliseconds / 1000;
    final path = await _rec.stop();
    setState(() {});
    _enqueue(path, offset);
  }

  void _enqueue(String? path, double offset) {
    if (path == null) return;
    setState(() => _pending++);
    final eventName = _event.text.trim().isEmpty ? 'Meeting' : _event.text.trim();
    _queue = _queue.then((_) async {
      try {
        final res = await Api.processSession(path, eventName);
        if (!mounted) return;
        setState(() {
          for (final seg in res['transcript'] as List) {
            final speaker = seg['speaker'] as String;
            _lines.add(_Line(offset + (seg['start'] as num).toDouble(), speaker, seg['text'], seg['emotion_emoji'] ?? ''));
            _talkCount[speaker] = (_talkCount[speaker] ?? 0) + 1;
          }
        });
        _scrollToEnd();
      } catch (e) {
        if (mounted) showError(context, 'Chunk failed: $e');
      } finally {
        await Recorder.deleteFile(path);
        if (mounted) setState(() => _pending--);
      }
    });
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.animateTo(_scroll.position.maxScrollExtent,
            duration: const Duration(milliseconds: 250), curve: Curves.easeOut);
      }
    });
  }

  String _ts(double s) {
    final d = Duration(milliseconds: (s * 1000).round());
    return '${d.inMinutes.toString().padLeft(2, '0')}:${(d.inSeconds % 60).toString().padLeft(2, '0')}';
  }

  Future<void> _copy() async {
    final buf = StringBuffer('${_event.text}\n\n');
    for (final l in _lines) {
      buf.writeln('[${_ts(l.start)}] ${l.speaker}: ${l.text}');
    }
    await Clipboard.setData(ClipboardData(text: buf.toString()));
    if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Transcript copied')));
  }

  Color _speakerColor(String name) {
    if (name == 'Unknown') return Colors.grey;
    const palette = [Colors.indigo, Colors.teal, Colors.deepOrange, Colors.purple, Colors.green, Colors.pink];
    return palette[name.hashCode.abs() % palette.length];
  }

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    final scheme = Theme.of(context).colorScheme;
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
          child: Row(children: [
            Expanded(
              child: TextField(
                controller: _event,
                enabled: !_live,
                decoration: const InputDecoration(labelText: 'Meeting name', border: OutlineInputBorder(), isDense: true),
              ),
            ),
            const SizedBox(width: 8),
            IconButton(
              tooltip: 'Copy transcript',
              onPressed: _lines.isEmpty ? null : _copy,
              icon: const Icon(Icons.copy),
            ),
          ]),
        ),
        if (_talkCount.isNotEmpty)
          SizedBox(
            height: 40,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              children: [
                for (final e in _talkCount.entries)
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: Chip(
                      visualDensity: VisualDensity.compact,
                      avatar: CircleAvatar(backgroundColor: _speakerColor(e.key), radius: 6),
                      label: Text('${e.key} · ${e.value}'),
                    ),
                  ),
              ],
            ),
          ),
        Expanded(
          child: _lines.isEmpty
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(32),
                    child: Text(
                      _live
                          ? 'Listening… the first lines appear about ${_chunk.inSeconds}s in.'
                          : 'Start a meeting to get a live transcript with speaker names and mood.',
                      textAlign: TextAlign.center,
                      style: text.bodyLarge?.copyWith(color: scheme.onSurfaceVariant),
                    ),
                  ),
                )
              : ListView.builder(
                  controller: _scroll,
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  itemCount: _lines.length,
                  itemBuilder: (_, i) {
                    final l = _lines[i];
                    return Padding(
                      padding: const EdgeInsets.symmetric(vertical: 6),
                      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        CircleAvatar(
                          radius: 16,
                          backgroundColor: _speakerColor(l.speaker),
                          child: Text(l.speaker[0], style: const TextStyle(color: Colors.white)),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            Text('${l.speaker}  ${_ts(l.start)}  ${l.emoji}',
                                style: text.labelMedium?.copyWith(color: scheme.onSurfaceVariant)),
                            Text(l.text, style: text.bodyLarge),
                          ]),
                        ),
                      ]),
                    );
                  },
                ),
        ),
        if (_pending > 0)
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(children: [
              const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2)),
              const SizedBox(width: 8),
              Text('Transcribing $_pending chunk${_pending > 1 ? 's' : ''}…', style: text.bodySmall),
            ]),
          ),
        Padding(
          padding: const EdgeInsets.all(16),
          child: SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              style: FilledButton.styleFrom(
                backgroundColor: _live ? scheme.error : scheme.primary,
                padding: const EdgeInsets.symmetric(vertical: 16),
              ),
              onPressed: _live ? _stop : _start,
              icon: Icon(_live ? Icons.stop : Icons.fiber_manual_record),
              label: Text(_live
                  ? 'End meeting  ${_elapsed.inMinutes.toString().padLeft(2, '0')}:${(_elapsed.inSeconds % 60).toString().padLeft(2, '0')}'
                  : 'Start live meeting'),
            ),
          ),
        ),
      ],
    );
  }
}
