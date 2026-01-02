import 'package:flutter/material.dart';
{%- if cookiecutter.use_riverpod == 'y' %}
import 'package:flutter_riverpod/flutter_riverpod.dart';
{%- endif %}

{%- if cookiecutter.use_riverpod == 'y' %}
class SettingsScreen extends ConsumerWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
{%- else %}
class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
{%- endif %}
    return Scaffold(
      appBar: AppBar(
        title: const Text('Settings'),
        backgroundColor: Theme.of(context).colorScheme.inversePrimary,
      ),
      body: ListView(
        children: <Widget>[
          ListTile(
            leading: const Icon(Icons.palette),
            title: const Text('Theme'),
            subtitle: const Text('Change app appearance'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () {
              // TODO: Implement theme settings
            },
          ),
          const Divider(),
          ListTile(
            leading: const Icon(Icons.info),
            title: const Text('About'),
            subtitle: const Text('{{ cookiecutter.project_name }} v0.1.0'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () {
              showAboutDialog(
                context: context,
                applicationName: '{{ cookiecutter.project_name }}',
                applicationVersion: '0.1.0',
                applicationLegalese: '© 2025 {{ cookiecutter.author_name }}',
              );
            },
          ),
        ],
      ),
    );
  }
}
