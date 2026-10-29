"""Accessibility hit tests and Unicode control packets; no real device input."""
import json
import struct
import unittest
from core.devices.controls import Control,parse_layout,hit_test,MAX_LAYOUT,MAX_LAYOUT_NODES
from core.devices.input_layout import input_context
from core.devices.mirroring.android import control_packet


XML = '''<hierarchy rotation="0"><node bounds="[0,0][200,400]" class="Layout">
<node bounds="[20,40][180,90]" class="android.widget.EditText" text="private value" resource-id="name" enabled="true"/>
<node bounds="[20,110][180,150]" class="android.widget.Button" clickable="true" text="确定"/>
<node bounds="[20,170][180,200]" class="android.widget.TextView" text="说明"/>
<node bounds="[20,220][180,260]" class="android.widget.EditText" enabled="false"/>
</node></hierarchy>'''


class ControlTests(unittest.TestCase):
    def test_explicit_read_only_or_noneditable_state_overrides_an_input_type(self):
        for flags in ({'editable':False},{'isEditable':'false'},{'text-editable':'0'},
                      {'readOnly':True},{'readonly':'true'},{'read-only':1},
                      {'isReadOnly':'true'},{'aria-readonly':'true'},
                      {'editable':True,'readOnly':True},
                      {'editable':False,'isEditable':True}):
            raw = json.dumps({'attributes':{'type':'TextInput','bounds':'[0,0][200,400]',
                'id':'result','text':'display only','clickable':True,'longClickable':True,**flags}})
            with self.subTest(flags=flags):
                controls = parse_layout(raw,(200,400),include_text=True,include_static=True)
                self.assertFalse(controls[0].editable)
                self.assertIsNone(controls[0].text)
                self.assertEqual(input_context(controls),())

    def test_android_readonly_edittext_is_not_imported_as_a_field(self):
        raw = '''<node bounds="[0,0][200,400]" class="android.widget.EditText"
            resource-id="result" editable="false" clickable="true" text="display only"/>'''
        controls = parse_layout(raw,(200,400),include_text=True,include_static=True)
        self.assertFalse(controls[0].editable)
        self.assertEqual(input_context(controls),())

    def test_flutter_selectable_text_is_excluded_while_real_single_and_multiline_fields_remain(self):
        children = [
            {'attributes':{'type':'TextInput','id':'name','bounds':'[20,40][180,90]',
                'clickable':'true','focused':'false','text':'name'}},
            {'attributes':{'type':'TextArea','id':'body','bounds':'[20,100][180,200]',
                'editable':'true','clickable':'false','text':'line 1\nline 2'}},
            {'attributes':{'type':'TextInput','id':'result','bounds':'[20,220][180,380]',
                'clickable':'false','longClickable':'true','focused':'true','text':'read-only result'}},
        ]
        raw = json.dumps({'attributes':{'type':'XComponent','bounds':'[0,0][200,400]'},
                          'children':[{'attributes':{'type':'View'},'children':children}]})
        controls = parse_layout(raw,(200,400),include_text=True,include_static=True)
        display = input_context(controls)
        self.assertEqual([c.identifier for c in display],['name','body'])
        self.assertTrue(all(c.native_surface for c in display))
        self.assertTrue(display[1].multiline)
        result = next(c for c in controls if c.identifier == 'result')
        self.assertFalse(result.editable)
        self.assertIsNone(result.text)

    def test_readonly_sibling_does_not_turn_one_field_label_binding_into_a_multifield_group(self):
        raw = json.dumps({'attributes':{'type':'Page','bounds':'[0,0][200,400]'},'children':[
            {'attributes':{'type':'FormItem'},'children':[
                {'attributes':{'type':'Text','bounds':'[20,20][180,40]','text':'name label'}},
                {'attributes':{'type':'TextInput','id':'name','bounds':'[20,50][180,90]'}},
                {'attributes':{'type':'TextInput','id':'result','bounds':'[20,100][180,300]',
                    'editable':False,'text':'read-only result'}},
            ]},
        ]})
        display = input_context(parse_layout(raw,(200,400),include_text=True,include_static=True))
        self.assertEqual([c.identifier for c in display if c.editable],['name'])
        self.assertEqual([c.label for c in display if not c.editable],['name label'])

    def test_empty_capability_attributes_do_not_suppress_normal_native_input_types(self):
        raw = json.dumps({'attributes':{'type':'TextArea','bounds':'[0,0][200,400]',
            'editable':'','readOnly':'','text':'line 1\nline 2'}})
        control, = parse_layout(raw,(200,400),include_text=True)
        self.assertTrue(control.editable)
        self.assertTrue(control.multiline)

    def test_identity_uses_runtime_nodes_and_logical_labels_independently_of_values_and_focus(self):
        def layout(text, focused=False, label='第二项', window=7, node=102, top=180):
            return json.dumps({'attributes':{'type':'Page','bounds':'[0,0][360,720]',
                'bundleName':'example','hostWindowId':window},'children':[
                {'attributes':{'type':'Text','bounds':'[20,20][340,44]','text':'unrelated '+text}},
                {'attributes':{'type':'FormItem'},'children':[
                    {'attributes':{'type':'Text','bounds':'[20,60][340,84]','text':label}},
                    {'attributes':{'type':'TextInput','bounds':f'[20,{top}][340,{top+50}]',
                        'accessibilityId':node,'hashcode':200,'hierarchy':'ROOT,0,1,1',
                        'text':text,'focused':focused}}]},
            ]})
        def entry(raw, static=True):
            return next(c for c in parse_layout(raw,(360,720),include_text=True,include_static=static) if c.editable)
        original = entry(layout('old'))
        changed = entry(layout('new',focused=True))
        self.assertTrue(original.runtime_id)
        self.assertTrue(original.binding)
        self.assertEqual(original.runtime_id,changed.runtime_id)
        self.assertEqual(original.binding,changed.binding)
        self.assertEqual(original.view_id,changed.view_id)
        self.assertEqual(original.view_id,entry(layout('old'),static=False).view_id)
        self.assertNotEqual(original.runtime_id,entry(layout('old',window=8)).runtime_id)
        self.assertNotEqual(original.runtime_id,entry(layout('old',node=103)).runtime_id)
        self.assertNotEqual(original.binding,entry(layout('old',label='第一项')).binding)
        self.assertNotEqual(original.view_id,entry(layout('old',top=80)).view_id)

    def test_actionable_only_video_scaling_and_editable_values_are_not_exported(self):
        controls = parse_layout(XML,(100,200),(200,400))
        self.assertEqual(len(controls),2)
        entry = hit_test(controls,(50,30))
        self.assertTrue(entry.editable)
        self.assertEqual(entry.bounds,(10,20,90,45))
        self.assertEqual(entry.label,'')
        self.assertNotIn('private value',repr(controls))
        self.assertEqual(hit_test(controls,(50,60)).label,'确定')
        self.assertIsNone(hit_test(controls,(50,90)))

    def test_harmony_nested_json_attributes_and_smallest_hit(self):
        raw = json.dumps({'result':{'attributes':{'bounds':'[0,0][200,400]','type':'Button'},'children':[
            {'attributes':{'bounds':{'left':20,'top':40,'right':180,'bottom':90},'type':'TextInput','text':'secret','id':'输入'}}]}})
        controls = parse_layout(raw,(100,200),(200,400))
        self.assertTrue(hit_test(controls,(50,30)).editable)
        self.assertEqual(hit_test(controls,(50,30)).identifier,'输入')

    def test_android_empty_description_keeps_visible_label_text(self):
        raw = '<node bounds="[0,0][360,720]"><node bounds="[20,60][340,90]" class="android.widget.TextView" content-desc="" text="姓名"/></node>'
        controls = parse_layout(raw,(360,720),include_static=True)
        self.assertEqual(next(c for c in controls if c.kind.endswith('TextView')).label,'姓名')

    def test_input_context_keeps_only_bound_static_text_and_inputs(self):
        entry = Control((80,100,340,145),'TextInput',True)
        body = Control((30,300,340,460),'TextArea',True,multiline=True)
        labels = (
            Control((80,75,340,94),'Text',False,label='姓名',input_label=True),
            Control((80,150,340,172),'android.widget.TextView',False,label='请输入全名',input_label=True),
            Control((20,104,74,135),'Label',False,label='名字',input_label=True),
            Control((30,270,340,294),'Text',False,label='说明',input_label=True),
        )
        hidden = (
            Control((0,0,360,720),'Layout',False),
            Control((20,5,340,30),'Text',False,label='远处标题'),
            Control((80,146,340,170),'Text',False,label='距离很近但未绑定的文字'),
            Control((80,175,340,215),'Button',False,label='提交'),
            Control((90,180,330,205),'Text',False,label='按钮内部文字'),
            Control((90,105,330,140),'Text',False,label='输入框内部内容'),
            Control((342,104,358,135),'Text',False,label='可点击文字',clickable=True),
            Control((30,270,340,294),'Text',False,label='密码',password=True),
        )
        self.assertEqual(input_context((entry,body,*labels,*hidden)),(entry,body,*labels))
        self.assertEqual(input_context(hidden),())

    def test_label_binding_uses_the_form_item_tree_even_when_the_text_is_far_away(self):
        raw = json.dumps({'attributes':{'type':'Column','bounds':'[0,0][360,720]'},'children':[
            {'attributes':{'type':'Text','bounds':'[20,132][340,152]','text':'近但无关联'}},
            {'attributes':{'type':'FormItem','clickable':True},'children':[
                {'attributes':{'type':'Text','bounds':'[20,600][340,624]','text':'关联标签'}},
                {'attributes':{'type':'Row'},'children':[
                    {'attributes':{'type':'TextInput','bounds':'[20,80][340,130]','id':'name','hint':'请输入姓名'}}]},
                {'attributes':{'type':'Button'},'children':[
                    {'attributes':{'type':'Text','bounds':'[24,164][336,196]','text':'按钮文字'}}]},
            ]},
            {'attributes':{'type':'FormItem'},'children':[
                {'attributes':{'type':'Text','bounds':'[20,250][340,274]','text':'第二项说明'}},
                {'attributes':{'type':'TextArea','bounds':'[20,280][340,460]','id':'body'}},
            ]},
        ]})
        controls = parse_layout(raw,(360,720),include_static=True)
        display = input_context(controls)
        self.assertEqual([c.label for c in display if not c.editable],['关联标签','第二项说明'])
        self.assertEqual(next(c for c in display if c.identifier == 'name').hint,'请输入姓名')

    def test_explicit_label_and_description_links_work_without_a_shared_parent(self):
        raw = '''<node bounds="[0,0][360,720]" class="Form">
<node bounds="[20,600][340,624]" class="android.widget.TextView" resource-id="name-label" text="姓名"/>
<node bounds="[20,640][340,664]" class="android.widget.TextView" resource-id="help" text="填写全名"/>
<node bounds="[20,100][340,150]" class="android.widget.EditText" resource-id="name" aria-labelledby="name-label" aria-describedby="help"/>
<node bounds="[20,200][340,224]" class="Label" text="姓氏" for="last"/>
<node bounds="[20,250][340,300]" class="android.widget.EditText" resource-id="app:id/last"/>
<node bounds="[20,151][340,175]" class="android.widget.TextView" text="无关邻居"/>
</node>'''
        display = input_context(parse_layout(raw,(360,720),include_static=True))
        self.assertEqual([c.label for c in display if not c.editable],['姓名','填写全名','姓氏'])

    def test_page_level_and_ambiguous_multi_field_text_is_not_inferred_as_a_label(self):
        for entries in (1,2):
            raw = json.dumps({'attributes':{'type':'Column','bounds':'[0,0][360,720]'},'children':[
                {'attributes':{'type':'Text','bounds':'[20,60][340,84]','text':'页面标题'}},
                *[{'attributes':{'type':'TextInput','bounds':f'[20,{100+i*100}][340,{150+i*100}]'}} for i in range(entries)],
            ]})
            display = input_context(parse_layout(raw,(360,720),include_static=True))
            self.assertEqual(len(display),entries)
            self.assertTrue(all(c.editable for c in display))
        raw = json.dumps({'attributes':{'type':'Page','bounds':'[0,0][360,720]'},'children':[
            {'attributes':{'type':'Column'},'children':[
                {'attributes':{'type':'Text','bounds':'[20,70][340,94]','text':'整页标题'}},
                {'attributes':{'type':'TextInput','bounds':'[20,100][340,150]'}},
            ]},
        ]})
        self.assertTrue(all(c.editable for c in input_context(parse_layout(raw,(360,720),include_static=True))))

    def test_label_references_can_target_a_component_containing_text(self):
        for label_side in (False,True):
            label = {'type':'Label','id':'name-label'}
            entry = {'type':'TextInput','bounds':'[20,100][340,150]','id':'name'}
            if label_side:
                label['labelFor'] = 'name'
            else:
                entry['labelledBy'] = 'name-label'
            raw = json.dumps({'attributes':{'type':'Column','bounds':'[0,0][360,720]'},'children':[
                {'attributes':label,'children':[
                    {'attributes':{'type':'Text','bounds':'[20,600][340,624]','text':'关联组件内的标签'}}]},
                {'attributes':entry},
                {'attributes':{'type':'Text','bounds':'[20,70][340,94]','text':'无关文字'}},
            ]})
            display = input_context(parse_layout(raw,(360,720),include_static=True))
            self.assertEqual([c.label for c in display if not c.editable],['关联组件内的标签'])

    def test_separate_single_input_branches_of_a_form_keep_their_own_labels(self):
        children = []
        for index in range(2):
            children.append({'attributes':{'type':'Column'},'children':[
                {'attributes':{'type':'Text','bounds':f'[20,{60+index*150}][340,{84+index*150}]','text':f'字段{index}'}},
                {'attributes':{'type':'TextInput','bounds':f'[20,{100+index*150}][340,{150+index*150}]'}},
            ]})
        raw = json.dumps({'attributes':{'type':'Column','bounds':'[0,0][360,720]'},'children':children})
        display = input_context(parse_layout(raw,(360,720),include_static=True))
        self.assertEqual([c.label for c in display if not c.editable],['字段0','字段1'])

    def test_rotation_and_malformed_or_oversized_layout_are_rejected(self):
        for raw in ('<!DOCTYPE node [<!ENTITY x "foo">]><node/>','not a tree','a'*(MAX_LAYOUT+1)):
            with self.assertRaises(ValueError):
                parse_layout(raw,(100,200))
        with self.assertRaises(ValueError):
            parse_layout(XML,(200,100),(200,400))

    def test_deep_harmony_page_maps_input_without_a_wrapper_depth_limit(self):
        node = {'attributes':{'bounds':'[20,40][180,90]','type':'TextInput','text':'private value'}}
        for _ in range(100):
            node = {'attributes':{'bounds':'[0,0][200,400]','type':'Layout'},'children':[node]}
        raw = json.dumps({'result':{'data':json.dumps(node)}})
        controls = parse_layout(raw,(100,200),(200,400))
        self.assertEqual(len(controls),1)
        self.assertTrue(hit_test(controls,(50,30)).editable)
        self.assertNotIn('private value',repr(controls))

    def test_node_limit_accepts_exact_capacity_and_rejects_overflow_for_json_and_xml(self):
        node = {'bounds':'[0,0][200,400]','type':'Layout'}
        for count in (MAX_LAYOUT_NODES,MAX_LAYOUT_NODES+1):
            for raw in (json.dumps([node]*count),'<hierarchy>'+ '<node bounds="[0,0][200,400]"/>'*count+'</hierarchy>'):
                with self.subTest(count=count,format=raw[0]):
                    self.assertLess(len(raw.encode('utf-8')),MAX_LAYOUT)
                    if count == MAX_LAYOUT_NODES:
                        self.assertEqual(parse_layout(raw,(100,200)),())
                    else:
                        with self.assertRaisesRegex(ValueError,'控件节点过多'):
                            parse_layout(raw,(100,200))

    def test_android_utf8_clipboard_paste_has_full_length_and_select_all_meta(self):
        text = '中文🙂\n引号\"和空格'
        packet = control_packet({'type':'text','text':text},(100,200))
        self.assertEqual(struct.unpack('>BQBI',packet[:14]),(9,0,1,len(text.encode('utf-8'))))
        self.assertEqual(packet[14:].decode('utf-8'),text)
        select = control_packet({'type':'select_all'},(100,200))
        self.assertEqual(struct.unpack('>BBIII',select[:14]),(0,0,29,0,0x1000))

    def test_android_dump_uses_unique_file_and_removes_it_after_parse(self):
        from contextlib import nullcontext
        from pathlib import Path
        from unittest.mock import Mock
        from core.devices.controls import android_layout
        from core.devices import DeviceRef
        service = Mock()
        service.operation.side_effect = lambda owner:nullcontext()
        service.shell.side_effect = ['UI hierarchy dumped', 'Physical size: 200x400','']
        service.pull.side_effect = lambda dev,remote,local,timeout:Path(local).write_text(XML,encoding='utf-8')
        controls = android_layout(service,DeviceRef('android','QA'),(100,200))
        self.assertEqual(len(controls),2)
        remote = service.shell.call_args_list[0].args[1][-1]
        self.assertIn('worknode-ui-',remote)
        self.assertEqual(service.shell.call_args_list[-1].args[1],['rm','-f',remote])


if __name__ == '__main__':
    unittest.main()
