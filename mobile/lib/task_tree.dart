import 'package:flutter/material.dart';

String taskPathKey(Map<String, dynamic> task) =>
    (task['path'] as List).join('.');

/// Exactly one selected heading, matching the Windows work tree.
class TaskTree extends StatelessWidget {
  final List<Map<String, dynamic>> tasks;
  final String selected;
  final ValueChanged<String>? onChanged;
  const TaskTree(
      {required this.tasks,
      required this.selected,
      required this.onChanged,
      super.key});

  @override
  Widget build(BuildContext context) => Column(children: [
        for (final task in tasks)
          Padding(
            padding: EdgeInsets.only(
                left: (task['depth'] as int).clamp(0, 3) * 12.0),
            child: RadioListTile<String>(
                key: ValueKey('task-${taskPathKey(task)}'),
                value: taskPathKey(task),
                groupValue: selected,
                onChanged:
                    onChanged == null ? null : (value) => onChanged!(value!),
                contentPadding: EdgeInsets.zero,
                title: Text(task['title'] as String),
                subtitle: (task['status'] as String).isEmpty
                    ? null
                    : Text(task['status'] as String)),
          ),
      ]);
}
