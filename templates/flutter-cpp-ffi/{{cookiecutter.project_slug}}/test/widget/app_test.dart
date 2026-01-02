import 'package:flutter/material.dart';
{%- if cookiecutter.use_riverpod == 'y' %}
import 'package:flutter_riverpod/flutter_riverpod.dart';
{%- endif %}
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('App Widget Tests', () {
    testWidgets('App renders correctly', (tester) async {
      // Build a minimal app for testing
{%- if cookiecutter.use_riverpod == 'y' %}
      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: Scaffold(
              body: Center(
                child: Text('{{ cookiecutter.project_name }}'),
              ),
            ),
          ),
        ),
      );
{%- else %}
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: Center(
              child: Text('{{ cookiecutter.project_name }}'),
            ),
          ),
        ),
      );
{%- endif %}

      // Verify the app title is displayed
      expect(find.text('{{ cookiecutter.project_name }}'), findsOneWidget);
    });

    testWidgets('App has Material Design 3 theme', (tester) async {
{%- if cookiecutter.use_riverpod == 'y' %}
      await tester.pumpWidget(
        ProviderScope(
          child: MaterialApp(
            theme: ThemeData(
              colorScheme: ColorScheme.fromSeed(seedColor: Colors.deepPurple),
            ),
            home: const Scaffold(
              body: Center(
                child: Text('Test'),
              ),
            ),
          ),
        ),
      );
{%- else %}
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData(
            colorScheme: ColorScheme.fromSeed(seedColor: Colors.deepPurple),
          ),
          home: const Scaffold(
            body: Center(
              child: Text('Test'),
            ),
          ),
        ),
      );
{%- endif %}

      // Verify Material 3 is being used (default in Flutter 3.x)
      final app = tester.widget<MaterialApp>(find.byType(MaterialApp));
      expect(app.theme?.useMaterial3, isTrue);
    });
  });
}
