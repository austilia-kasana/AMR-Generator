from pathlib import Path
import amr_font_codec as codec
KEY='CONFIRMGREATPROJECT_MOVE_TEXT'
def write_warning(target,chinese):
    file=Path(target)/'localisation/replace/00_amr_move_warning_l_english.yml'
    file.parent.mkdir(parents=True,exist_ok=True)
    if chinese:
        text='确定将$GREATPROJECT|Y$搬迁至$PROVINCE$？\\n§Y通用提示（未检测施工状态）§!\\n本国或附庸的在建升级可能留在原省，建议完工后再搬迁。'
        body=codec.encode(text)
        if codec.decode(body)!=text:raise ValueError('warning codec mismatch')
    else:
        body='Move $GREATPROJECT|Y$ to $PROVINCE$?\\n§YGeneral warning (orders not checked)§!\\nYour upgrades or those of a subject may stay in the original province. Wait for completion before moving.'
    file.write_text('l_english:\n '+KEY+':0 "'+body+'"\n',encoding='utf-8-sig')
    return file
