import 'package:flutter/material.dart';

import 'screens/login.dart';
import 'screens/shell.dart';
import 'state.dart';
import 'theme.dart';
import 'ui.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await app.init();
  runApp(const HotelApp());
}

class HotelApp extends StatelessWidget {
  const HotelApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'The Grand Aurelia',
      debugShowCheckedModeBanner: false,
      theme: buildTheme(),
      scaffoldMessengerKey: messengerKey,
      home: ListenableBuilder(
        listenable: app,
        builder: (_, __) => app.loggedIn ? const Shell() : const LoginScreen(),
      ),
    );
  }
}
