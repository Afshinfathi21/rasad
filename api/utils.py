def simplify_widget(widget):
    wtype = widget['widget_type']
    data = widget['data']
    essential = {
        'widget_type': wtype,
        'uid': widget.get('uid'),
        'data': {}
    }

    if wtype == 'TITLE_ROW':
        essential['data'] = {
            'text': data['text'],
            'description': data.get('description')
        }
    elif wtype == 'I_MANUAL_INPUT_NUMBER_RANGE_ROW':
        essential['data'] = {
            'field': {'key': data['field']['key'], 'type': data['field']['type']},
            'unit': data.get('unit'),
            'title': data.get('title') or data.get('filter_page_title', ''),
            'validators': data.get('validators')  # keep for min/max constraints
        }
    elif wtype == 'I_TOGGLE_ROW':
        essential['data'] = {
            'field': {'key': data['field']['key'], 'type': data['field']['type']},
            'title': data['title']
        }
    elif wtype == 'I_LAZY_MULTI_SELECT_DISTRICT_ROW':
        essential['data'] = {
            'field': {'key': data['field']['key'], 'type': data['field']['type']},
            'filter_page_title': data.get('filter_page_title', ''),
            'placeholder': data.get('placeholder', ''),
            'bottom_sheet_title': data.get('bottom_sheet_title', '')
        }
    elif wtype == 'I_SINGLE_SELECT_ROW':
        essential['data'] = {
            'field': {'key': data['field']['key'], 'type': data['field']['type']},
            'title': data.get('title', ''),
            'placeholder': data.get('placeholder', ''),
            'options': data.get('options', []),
            'clearable': data.get('clearable', False)
        }
    elif wtype == 'I_MULTI_SELECT_V2_ROW':
        essential['data'] = {
            'field': {'key': data['field']['key'], 'type': data['field']['type']},
            'filter_page_title': data.get('filter_page_title', ''),
            'placeholder': data.get('placeholder', ''),
            'options': data.get('options', []),
            'select_all_key': data.get('select_all_key'),
            'select_all_title': data.get('select_all_title')
        }
    return essential