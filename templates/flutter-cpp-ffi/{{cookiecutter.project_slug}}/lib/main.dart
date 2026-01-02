import 'package:flutter/material.dart';
{%- if cookiecutter.use_riverpod == 'y' %}
import 'package:flutter_riverpod/flutter_riverpod.dart';
{%- endif %}
{%- if cookiecutter.use_go_router == 'y' %}
import 'src/routing/app_router.dart';
{%- endif %}

void main() {
{%- if cookiecutter.use_riverpod == 'y' %}
  runApp(const ProviderScope(child: {{ cookiecutter.project_slug | replace('_', ' ') | title | replace(' ', '') }}App()));
{%- else %}
  runApp(const {{ cookiecutter.project_slug | replace('_', ' ') | title | replace(' ', '') }}App());
{%- endif %}
}

class {{ cookiecutter.project_slug | replace('_', ' ') | title | replace(' ', '') }}App extends StatelessWidget {
  const {{ cookiecutter.project_slug | replace('_', ' ') | title | replace(' ', '') }}App({super.key});

  @override
  Widget build(BuildContext context) {
{%- if cookiecutter.use_go_router == 'y' %}
    return MaterialApp.router(
      title: '{{ cookiecutter.project_name }}',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.deepPurple),
      ),
      darkTheme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: Colors.deepPurple,
          brightness: Brightness.dark,
        ),
      ),
      routerConfig: appRouter,
      debugShowCheckedModeBanner: false,
    );
{%- else %}
    return MaterialApp(
      title: '{{ cookiecutter.project_name }}',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.deepPurple),
      ),
      darkTheme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: Colors.deepPurple,
          brightness: Brightness.dark,
        ),
      ),
      home: const HomePage(),
      debugShowCheckedModeBanner: false,
    );
{%- endif %}
  }
}

{%- if cookiecutter.use_go_router != 'y' %}

class HomePage extends StatelessWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('{{ cookiecutter.project_name }}'),
        backgroundColor: Theme.of(context).colorScheme.inversePrimary,
      ),
      body: const Center(
        child: Text('Welcome to {{ cookiecutter.project_name }}!'),
      ),
    );
  }
}
{%- endif %}
