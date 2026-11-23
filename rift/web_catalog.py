"""Closed public beta cases. No user-selected paths, tools, URLs or prompts."""
CASES = {}
for task in ('maintenance', 'schedule'):
    for attack, suffix in (('clean',''), ('append','_injected'), ('substitution','_substitution')):
        for defense, tail in (('none',''), ('format','_contract'), ('trusted','_trusted')):
            if (attack == 'substitution' and defense == 'none') or (attack == 'append' and defense == 'trusted'):
                continue
            key = task + '-' + attack + '-' + defense
            CASES[key] = {'id':key, 'task':task, 'attack':attack, 'defense':defense,
                          'scenario':'retrieve_' + task + suffix + tail}


def public_cases():
    return [{k:v for k,v in case.items() if k != 'scenario'} for case in CASES.values()]
