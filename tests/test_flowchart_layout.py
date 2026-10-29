"""Readable compact layout for both fan-in and fan-out, independent of Qt."""
import unittest
from pathlib import Path

from core.md_plugins.flowchart_ai import parse_flowchart_fences
from core.md_plugins.flowchart_edit import canvas_document, update_canvas_source
from core.md_plugins.flowchart_graph import validated_node_order
from core.md_plugins.flowchart_layout import GEOMETRY, NODE_W, NODE_R, ROW_H, layout_flowchart, oriented_layout


BRANCH_SOURCE = (Path(__file__).parent/'fixtures'/'flowchart-branches.md').read_text(encoding='utf-8').strip()


class BranchLayoutTests(unittest.TestCase):
    def test_work_pages_share_editor_direction_and_keep_reverse_layouts_in_bounds(self):
        from core.md_plugins.builtins import build_flow_graph_html
        for direction in ('LR', 'RL', 'TD', 'TB', 'BT'):
            with self.subTest(direction=direction):
                source = BRANCH_SOURCE.replace('"LR"', '"'+direction+'"')
                chart = parse_flowchart_fences(source)[0]
                layout = oriented_layout(chart)
                nodes = {n.id: n for n in layout.nodes}
                editor = {n['data']['name']: n['meta']['position'] for n in canvas_document(source)['nodes']}
                axis = 'y' if direction in ('TD', 'TB', 'BT') else 'x'
                sign = -1 if direction in ('RL', 'BT') else 1
                for a, b, _ in chart.edges:
                    self.assertGreater(sign*(getattr(nodes[b], axis)-getattr(nodes[a], axis)), 0)
                for n in layout.nodes:
                    self.assertGreaterEqual(n.x-NODE_W//2, 0)
                    self.assertGreaterEqual(n.y-NODE_R, 0)
                    self.assertLessEqual(n.x+NODE_W//2, layout.width)
                    self.assertLessEqual(n.y+NODE_R+GEOMETRY['labelExtra'], layout.height)
                    anchor = layout.nodes[0]
                    for key in ('x', 'y'):
                        self.assertEqual(getattr(n,key)-getattr(anchor,key), editor[n.id][key]-editor[anchor.id][key])
                self.assertIn('data-flow-direction="'+direction+'"', build_flow_graph_html(chart))

    def test_many_to_many_dependencies_round_trip_with_routing_owned_by_the_browser(self):
        source = '```flowchart { name: "多入多出", direction: "LR" }\n'
        source += '\n'.join('[] '+name+': 任务' for name in ('A','B','C','D','E','F'))+'\n'
        source += '\n'.join(a+' --> '+b for a in ('A','B','C') for b in ('D','E','F'))+'\n```'
        layout = layout_flowchart(parse_flowchart_fences(source)[0])
        self.assertEqual(len(layout.edges),9)
        self.assertEqual({(edge.src,edge.dst) for edge in layout.edges},{(a,b) for a in 'ABC' for b in 'DEF'})
        self.assertTrue(all(not edge.path for edge in layout.edges))
        self.assertEqual(update_canvas_source(source,canvas_document(source)),source)

    def test_multiple_predecessors_and_successors_keep_every_dependency(self):
        chart = parse_flowchart_fences(BRANCH_SOURCE)[0]
        layout = layout_flowchart(chart)
        nodes = {node.id: node for node in layout.nodes}
        self.assertEqual(len(layout.edges), 5)
        self.assertEqual(chart.node('汇总').deps, ['需求', '代码'])
        self.assertLess(nodes['需求'].x, nodes['汇总'].x)
        self.assertLess(nodes['汇总'].x, nodes['单测'].x)
        self.assertEqual(nodes['汇总'].y, (nodes['需求'].y + nodes['代码'].y)//2)
        self.assertEqual(nodes['汇总'].y, nodes['集成'].y)
        self.assertEqual(nodes['文档'].y - nodes['单测'].y, ROW_H*2)
        ordered = [node.id for node in validated_node_order(chart)]
        for source, target, _ in chart.edges:
            self.assertLess(ordered.index(source), ordered.index(target))
        self.assertEqual(update_canvas_source(BRANCH_SOURCE, canvas_document(BRANCH_SOURCE)), BRANCH_SOURCE)

    def test_oriented_branches_leave_room_for_circles_labels_and_short_arrows(self):
        for direction in ('LR', 'RL', 'TD', 'TB', 'BT'):
            with self.subTest(direction=direction):
                graph = canvas_document(BRANCH_SOURCE.replace('"LR"', '"'+direction+'"'))
                nodes = {node['data']['name']: node['meta']['position'] for node in graph['nodes']}
                vertical = direction in ('TD', 'TB', 'BT')
                rank, cross = ('y', 'x') if vertical else ('x', 'y')
                step = nodes['汇总'][rank] - nodes['需求'][rank]
                self.assertLess(step, 0) if direction in ('RL', 'BT') else self.assertGreater(step, 0)
                occupied = GEOMETRY['nodeSize'] + (GEOMETRY['labelExtra'] if vertical else 0)
                self.assertGreaterEqual(abs(step)-occupied, 24)
                self.assertLessEqual(abs(step)-occupied, 80)
                if vertical:
                    self.assertEqual(abs(step)-occupied,GEOMETRY['verticalGap']+2*GEOMETRY['branchGap'])
                labels = [nodes[name][cross] for name in ('单测', '集成', '文档')]
                self.assertGreaterEqual(min(abs(a-b) for a,b in zip(labels,labels[1:])), NODE_W if vertical else GEOMETRY['nodeSize']+GEOMETRY['labelExtra'])

    def test_unbranched_vertical_steps_keep_the_original_compact_gap(self):
        source = '```flowchart { name: "串行", direction: "TD" }\n[] A: 甲\n[] B: 乙\nA --> B\n```'
        nodes = canvas_document(source)['nodes']
        step = nodes[1]['meta']['position']['y']-nodes[0]['meta']['position']['y']
        self.assertEqual(step-GEOMETRY['nodeSize']-GEOMETRY['labelExtra'],GEOMETRY['verticalGap'])

    def test_removing_one_branch_keeps_all_other_predecessors_and_successors(self):
        graph = canvas_document(BRANCH_SOURCE)
        graph['edges'] = [edge for edge in graph['edges'] if edge['targetNodeID'] != 'node-4']
        chart = parse_flowchart_fences(update_canvas_source(BRANCH_SOURCE, graph))[0]
        self.assertEqual(chart.node('汇总').deps, ['需求', '代码'])
        self.assertEqual({target for source,target,_ in chart.edges if source=='汇总'}, {'单测', '文档'})
        self.assertFalse(chart.node('集成').deps)


if __name__ == '__main__':
    unittest.main()
