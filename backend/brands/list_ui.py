def choice_filter(name, label, choices, value, empty_label=None):
    options = list(choices)
    if empty_label is not None:
        options.insert(0, ("", empty_label))
    return {"name": name, "label": label, "options": options, "value": value}
