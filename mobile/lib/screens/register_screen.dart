import 'package:flutter/material.dart';

import '../api.dart';
import '../recorder.dart';
import '../widgets.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  static const _passage =
      'My name is spoken clearly today. I am registering my voice so the system '
      'can recognise me during class and meetings. The quick brown fox jumps over the lazy dog.';
  static const _minSeconds = 4;

  final _name = TextEditingController();
  final _rec = Recorder();
  bool _recording = false;
  bool _busy = false;
  DateTime? _startedAt;
  String? _clipPath;
  Map? _result;
  List<Speaker> _speakers = [];

  @override
  void initState() {
    super.initState();
    _loadSpeakers();
  }

  @override
  void dispose() {
    _rec.dispose();
    _name.dispose();
    super.dispose();
  }

  Future<void> _loadSpeakers() async {
    try {
      final s = await Api.listSpeakers();
      if (mounted) setState(() => _speakers = s);
    } catch (_) {}
  }

  Future<void> _toggle() async {
    if (_recording) {
      final path = await _rec.stop();
      final secs = DateTime.now().difference(_startedAt!).inMilliseconds / 1000;
      setState(() => _recording = false);
      if (secs < _minSeconds) {
        await Recorder.deleteFile(path);
        if (mounted) showError(context, 'Too short — read the whole passage (at least $_minSeconds s).');
        return;
      }
      setState(() => _clipPath = path);
      return;
    }
    if (!await _rec.ensurePermission()) {
      if (mounted) showError(context, 'Microphone permission is required');
      return;
    }
    await Recorder.deleteFile(_clipPath);
    await _rec.start('enroll');
    setState(() {
      _recording = true;
      _startedAt = DateTime.now();
      _clipPath = null;
      _result = null;
    });
  }

  Future<void> _submit() async {
    final name = _name.text.trim();
    if (name.isEmpty) {
      showError(context, 'Enter your name first');
      return;
    }
    setState(() => _busy = true);
    try {
      final res = await Api.enroll(name, _clipPath!);
      await Recorder.deleteFile(_clipPath);
      setState(() {
        _result = res;
        _clipPath = null;
      });
      _name.clear();
      _loadSpeakers();
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return RefreshIndicator(
      onRefresh: _loadSpeakers,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TextField(
            controller: _name,
            textCapitalization: TextCapitalization.words,
            decoration: const InputDecoration(labelText: 'Your name', border: OutlineInputBorder()),
          ),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('Read this aloud', style: text.labelLarge),
                const SizedBox(height: 8),
                Text(_passage, style: text.titleMedium),
              ]),
            ),
          ),
          const SizedBox(height: 24),
          Center(child: MicButton(recording: _recording, busy: _busy, recorder: _rec, onPressed: _toggle)),
          const SizedBox(height: 16),
          if (_clipPath != null && !_recording)
            FilledButton.icon(
              onPressed: _busy ? null : _submit,
              icon: const Icon(Icons.cloud_upload),
              label: const Text('Register voice'),
            ),
          if (_result != null)
            StatusBanner(ok: true, title: '${_result!['speaker']['name']} registered'),
          const SizedBox(height: 24),
          Text('Registered (${_speakers.length})', style: text.titleSmall),
          for (final s in _speakers)
            ListTile(leading: const Icon(Icons.record_voice_over), title: Text(s.name), dense: true),
        ],
      ),
    );
  }
}
