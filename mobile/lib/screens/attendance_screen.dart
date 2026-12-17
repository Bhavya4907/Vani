import 'dart:async';

import 'package:flutter/material.dart';

import '../api.dart';
import '../recorder.dart';
import '../widgets.dart';

/// Challenge-response attendance: the server issues a random sentence that
/// must be read live, so a pre-recorded clip of the attendee can't be used.
class AttendanceScreen extends StatefulWidget {
  const AttendanceScreen({super.key});

  @override
  State<AttendanceScreen> createState() => _AttendanceScreenState();
}

class _AttendanceScreenState extends State<AttendanceScreen> {
  final _event = TextEditingController(text: 'General');
  final _rec = Recorder();
  List<Speaker> _speakers = [];
  Speaker? _me;
  Challenge? _challenge;
  int _secondsLeft = 0;
  Timer? _countdown;
  bool _recording = false;
  bool _busy = false;
  Map? _result;

  @override
  void initState() {
    super.initState();
    _loadSpeakers();
  }

  @override
  void dispose() {
    _countdown?.cancel();
    _rec.dispose();
    _event.dispose();
    super.dispose();
  }

  Future<void> _loadSpeakers() async {
    try {
      final s = await Api.listSpeakers();
      if (!mounted) return;
      setState(() {
        _speakers = s;
        if (_me != null && !s.any((x) => x.id == _me!.id)) _me = null;
      });
    } catch (e) {
      if (mounted) showError(context, 'Could not load speakers: $e');
    }
  }

  Future<void> _getChallenge() async {
    if (_me == null) {
      showError(context, 'Select your name first');
      return;
    }
    setState(() { _busy = true; _result = null; });
    try {
      final c = await Api.newChallenge();
      _countdown?.cancel();
      setState(() { _challenge = c; _secondsLeft = c.expiresIn; });
      _countdown = Timer.periodic(const Duration(seconds: 1), (t) {
        if (!mounted) return t.cancel();
        setState(() => _secondsLeft--);
        if (_secondsLeft <= 0) {
          t.cancel();
          if (_recording) _rec.cancel();
          setState(() { _challenge = null; _recording = false; });
          showError(context, 'Sentence expired — get a new one');
        }
      });
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _toggle() async {
    if (!_recording) {
      if (!await _rec.ensurePermission()) {
        if (mounted) showError(context, 'Microphone permission is required');
        return;
      }
      await _rec.start('attend');
      setState(() => _recording = true);
      return;
    }
    final path = await _rec.stop();
    final challenge = _challenge!;
    _countdown?.cancel();
    setState(() { _recording = false; _busy = true; });
    try {
      final res = await Api.verifyChallenge(
        challengeId: challenge.id,
        speakerId: _me!.id,
        eventName: _event.text.trim().isEmpty ? 'General' : _event.text.trim(),
        audioPath: path!,
      );
      setState(() => _result = res);
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      await Recorder.deleteFile(path);
      // Challenges are single-use on the server, so always clear it
      if (mounted) setState(() { _busy = false; _challenge = null; });
    }
  }

  String _pct(dynamic v) => '${((v as num) * 100).round()}%';

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    final scheme = Theme.of(context).colorScheme;
    return RefreshIndicator(
      onRefresh: _loadSpeakers,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          DropdownButtonFormField<int>(
            initialValue: _me?.id,
            decoration: const InputDecoration(labelText: 'I am', border: OutlineInputBorder()),
            items: [for (final s in _speakers) DropdownMenuItem(value: s.id, child: Text(s.name))],
            onChanged: _challenge != null
                ? null
                : (id) => setState(() => _me = _speakers.firstWhere((s) => s.id == id)),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _event,
            enabled: _challenge == null,
            decoration: const InputDecoration(labelText: 'Class / event', border: OutlineInputBorder()),
          ),
          const SizedBox(height: 20),
          if (_challenge == null)
            FilledButton.icon(
              onPressed: _busy ? null : _getChallenge,
              icon: const Icon(Icons.shuffle),
              label: const Text('Get my sentence'),
            )
          else ...[
            Card(
              color: scheme.primaryContainer,
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Row(children: [
                    Text('Read this sentence aloud', style: text.labelLarge),
                    const Spacer(),
                    Text('${_secondsLeft}s', style: text.labelLarge?.copyWith(color: scheme.error)),
                  ]),
                  const SizedBox(height: 12),
                  Text('“${_challenge!.sentence}”',
                      style: text.headlineSmall?.copyWith(fontWeight: FontWeight.w600)),
                ]),
              ),
            ),
            const SizedBox(height: 24),
            Center(child: MicButton(recording: _recording, busy: _busy, recorder: _rec, onPressed: _toggle)),
          ],
          if (_busy && _challenge == null && _result == null)
            const Padding(padding: EdgeInsets.all(16), child: Center(child: CircularProgressIndicator())),
          const SizedBox(height: 20),
          if (_result != null)
            StatusBanner(
              ok: _result!['attendance_marked'] == true,
              title: _result!['message'],
              details: [
                'Sentence match: ${_pct(_result!['text_match'])} ${_result!['text_ok'] ? '✓' : '✗'}',
                'Voice match: ${_pct(_result!['voice_match'])} ${_result!['voice_ok'] ? '✓' : '✗'}',
                'Heard: “${_result!['heard_sentence']}”',
              ],
            ),
        ],
      ),
    );
  }
}
