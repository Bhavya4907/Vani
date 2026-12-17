import 'dart:io';

import 'package:path_provider/path_provider.dart';
import 'package:record/record.dart';

/// Records 16 kHz mono WAV files — the format the backend models expect.
class Recorder {
  final _rec = AudioRecorder();
  int _counter = 0;

  static const config = RecordConfig(
    encoder: AudioEncoder.wav,
    sampleRate: 16000,
    numChannels: 1,
    noiseSuppress: true,
  );

  Future<bool> ensurePermission() => _rec.hasPermission();

  Future<void> start(String tag) async {
    final dir = await getTemporaryDirectory();
    final path = '${dir.path}/${tag}_${DateTime.now().millisecondsSinceEpoch}_${_counter++}.wav';
    await _rec.start(config, path: path);
  }

  /// Returns the path of the finished file.
  Future<String?> stop() => _rec.stop();

  Future<void> cancel() => _rec.cancel();

  Future<double> level() async {
    final amp = await _rec.getAmplitude();
    // dBFS (-160..0) -> 0..1
    return ((amp.current + 50) / 50).clamp(0.0, 1.0);
  }

  Future<void> dispose() => _rec.dispose();

  static Future<void> deleteFile(String? path) async {
    if (path == null) return;
    try {
      await File(path).delete();
    } catch (_) {}
  }
}
