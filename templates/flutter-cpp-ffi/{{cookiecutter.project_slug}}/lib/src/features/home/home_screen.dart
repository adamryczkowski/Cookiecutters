import 'package:flutter/material.dart';
{%- if cookiecutter.use_riverpod == 'y' %}
import 'package:flutter_riverpod/flutter_riverpod.dart';
{%- endif %}
{%- if cookiecutter.use_go_router == 'y' %}
import 'package:go_router/go_router.dart';
{%- endif %}

import '../../ffi/native_library.dart';

{%- if cookiecutter.use_riverpod == 'y' %}
class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
{%- else %}
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
{%- endif %}
    return Scaffold(
      appBar: AppBar(
        title: const Text('{{ cookiecutter.project_name }}'),
        backgroundColor: Theme.of(context).colorScheme.inversePrimary,
        actions: <Widget>[
{%- if cookiecutter.use_go_router == 'y' %}
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: () => context.push('/settings'),
            tooltip: 'Settings',
          ),
{%- endif %}
        ],
      ),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: <Widget>[
            const Text(
              'Welcome to {{ cookiecutter.project_name }}!',
              style: TextStyle(fontSize: 24),
            ),
            const SizedBox(height: 24),
            const Text(
              'Native Library Demo:',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 8),
            FutureBuilder<int>(
              future: Future<int>.value(NativeLibrary.add(40, 2)),
              builder: (context, snapshot) {
                if (snapshot.hasData) {
                  return Text(
                    '40 + 2 = ${snapshot.data}',
                    style: const TextStyle(fontSize: 20),
                  );
                }
                return const CircularProgressIndicator();
              },
            ),
            const SizedBox(height: 16),
            Text(
              'Platform: ${NativeLibrary.platformVersion}',
              style: const TextStyle(fontSize: 16),
            ),
          ],
        ),
      ),
    );
  }
}
