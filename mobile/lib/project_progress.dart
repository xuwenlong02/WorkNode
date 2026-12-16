import 'package:flutter/material.dart';
import 'companion_state.dart';

class ProgressSummary extends StatelessWidget {
  final ProjectProgress project;
  const ProgressSummary({required this.project, super.key});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final color = switch (project.status) {
      'blocked' || 'error' => theme.colorScheme.error,
      'running' || 'done' => theme.colorScheme.primary,
      _ => theme.colorScheme.onSurfaceVariant,
    };
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(project.name,
          style: theme.textTheme.titleMedium
              ?.copyWith(fontWeight: FontWeight.w700)),
      const SizedBox(height: 4),
      Text(
          '${statusNames[project.status] ?? project.status} · '
          '${project.total == 0 ? '暂无计划步骤' : '${project.done}/${project.total} 个步骤完成'}',
          style: theme.textTheme.bodyMedium?.copyWith(color: color)),
      if (project.total > 0) ...[
        const SizedBox(height: 10),
        ClipRRect(
            borderRadius: BorderRadius.circular(3),
            child: LinearProgressIndicator(
                value: (project.done / project.total).clamp(0.0, 1.0),
                minHeight: 5,
                semanticsLabel: '计划步骤完成比例')),
      ],
    ]);
  }
}
