import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:voice_attend/main.dart';

void main() {
  testWidgets('shows the three tabs', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await tester.pumpWidget(const VoiceAttendApp());
    await tester.pump();
    await tester.pump();
    expect(find.text('Register'), findsOneWidget);
    expect(find.text('Attendance'), findsOneWidget);
    expect(find.text('Meeting'), findsOneWidget);
  });
}
