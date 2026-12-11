import 'package:flutter/material.dart';

import '../state.dart';
import '../theme.dart';
import 'brand.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  late final url = TextEditingController(text: app.api.baseUrl);
  final user = TextEditingController();
  final pass = TextEditingController();
  bool busy = false;
  String? error;

  Future<void> submit() async {
    setState(() {
      busy = true;
      error = null;
    });
    final e = await app.login(url.text, user.text, pass.text);
    if (mounted) setState(() {
      busy = false;
      error = e;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Backdrop(
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 420),
                child: Column(
                  children: [
                    const Brand(),
                    const SizedBox(height: 28),
                    Container(
                      padding: const EdgeInsets.all(22),
                      decoration: BoxDecoration(
                        color: card.withAlpha(240),
                        borderRadius: BorderRadius.circular(22),
                        border: Border.all(color: gold.withAlpha(100), width: 1.2),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withAlpha(100),
                            blurRadius: 16,
                            offset: const Offset(0, 6),
                          ),
                        ],
                      ),
                      child: Column(
                        children: [
                          TextField(
                            controller: user,
                            decoration: const InputDecoration(
                              labelText: 'Username',
                              prefixIcon: Icon(Icons.person_outline, color: gold),
                            ),
                          ),
                          const SizedBox(height: 14),
                          TextField(
                            controller: pass,
                            obscureText: true,
                            onSubmitted: (_) => submit(),
                            decoration: const InputDecoration(
                              labelText: 'Password',
                              prefixIcon: Icon(Icons.lock_outline, color: gold),
                            ),
                          ),
                          const SizedBox(height: 14),
                          TextField(
                            controller: url,
                            decoration: const InputDecoration(
                              labelText: 'Server address',
                              prefixIcon: Icon(Icons.dns_outlined, color: gold),
                            ),
                          ),
                          if (error != null) ...[
                            const SizedBox(height: 14),
                            Text(
                              error!,
                              style: const TextStyle(color: badRed, fontWeight: FontWeight.w600),
                              textAlign: TextAlign.center,
                            ),
                          ],
                          const SizedBox(height: 22),
                          FilledButton(
                            onPressed: busy ? null : submit,
                            child: Text(busy ? 'SIGNING IN...' : 'SIGN IN'),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
