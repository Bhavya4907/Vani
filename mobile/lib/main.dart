import 'package:flutter/material.dart';

import 'api.dart';
import 'screens/attendance_screen.dart';
import 'screens/meeting_screen.dart';
import 'screens/register_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  // Show errors on screen instead of a blank/frozen release build
  ErrorWidget.builder = (details) => Material(
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Text('Error:\n${details.exceptionAsString()}', style: const TextStyle(color: Colors.red)),
          ),
        ),
      );
  // Draw the first frame right away; the saved server URL loads in the background
  runApp(const VoiceAttendApp());
}

class VoiceAttendApp extends StatelessWidget {
  const VoiceAttendApp({super.key});

  @override
  Widget build(BuildContext context) {
    final seed = Colors.indigo;
    return MaterialApp(
      title: 'VoiceAttend',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: seed, useMaterial3: true),
      darkTheme: ThemeData(colorSchemeSeed: seed, brightness: Brightness.dark, useMaterial3: true),
      home: const HomeShell(),
    );
  }
}

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _tab = 0;
  bool _ready = false;
  static const _titles = ['Register Voice', 'Mark Attendance', 'Live Meeting'];

  @override
  void initState() {
    super.initState();
    Api.load().whenComplete(() {
      if (mounted) setState(() => _ready = true);
    });
  }

  Future<void> _openSettings() async {
    final ctrl = TextEditingController(text: Api.baseUrl);
    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Server'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextField(
              controller: ctrl,
              keyboardType: TextInputType.url,
              decoration: const InputDecoration(labelText: 'Backend URL', hintText: 'http://192.168.1.10:8000'),
            ),
            const SizedBox(height: 12),
            const Text('Run the backend with  --host 0.0.0.0  and use your PC\'s LAN IP. Phone and PC must be on the same Wi-Fi.'),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Save')),
        ],
      ),
    );
    if (saved != true) return;
    await Api.setBaseUrl(ctrl.text);
    final ok = await Api.ping();
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(ok ? 'Connected to ${Api.baseUrl}' : 'Could not reach ${Api.baseUrl}')),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (!_ready) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    return Scaffold(
      appBar: AppBar(
        title: Text(_titles[_tab]),
        actions: [IconButton(icon: const Icon(Icons.settings), tooltip: 'Server settings', onPressed: _openSettings)],
      ),
      // IndexedStack keeps a live meeting running while you switch tabs
      body: IndexedStack(
        index: _tab,
        children: const [RegisterScreen(), AttendanceScreen(), MeetingScreen()],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.person_add_alt_1), label: 'Register'),
          NavigationDestination(icon: Icon(Icons.how_to_reg), label: 'Attendance'),
          NavigationDestination(icon: Icon(Icons.forum), label: 'Meeting'),
        ],
      ),
    );
  }
}
