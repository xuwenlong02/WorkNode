"""Insert standalone Markdown blocks through an already captured source boundary."""


def join_blocks(source,text,newline):
    if not source or not text:
        return source+text
    left,right = source.replace('\r\n','\n'),text.replace('\r\n','\n')
    existing = len(left)-len(left.rstrip('\n'))+len(right)-len(right.lstrip('\n'))
    return source+newline*max(0,2-existing)+text


def insert_markdown_block(source,text,offset):
    if type(offset) is not int or not 0<=offset<=len(source):
        raise ValueError('插入位置已失效，请在当前位置重新打开右键菜单')
    newline = '\r\n' if '\r\n' in source else '\n'
    text = text.replace('\r\n','\n').replace('\n',newline)
    inserted = join_blocks(source[:offset],text,newline)
    return join_blocks(inserted,source[offset:],newline) if source[offset:] else inserted
