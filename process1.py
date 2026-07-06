import requests
from google.transit import gtfs_realtime_pb2

# Line prefix to colour letter mapping
LINES = {
    # Ferny Grove/Beenleigh - RED
    'BN': 'r',
    'FG': 'r',
    
    # Springfield/Redcliffe Peninsula - TEAL
    'SP': 't',
    'RP': 't',
    
    # Cleveland/Shorncliffe - BLUE
    'CL': 'b',
    'SH': 'b',
    
    # Gold Coast/Airport - YELLOW
    'VL': 'y',
    'BD': 'y',
    
    # Rosewood/Ipswich/Caboolture/Sunshine Coast - GREEN
    'RW': 'g',
    'IP': 'g',
    'CA': 'g',
    'GY': 'g',
    'NA': 'g',
    
    # City/Doomben - PURPLE
    'DB': 'p',
}

# LED definitions: index -> (station_id, colour)
LEDS = {
    0: ('albsta', 'p'),
    1: ('albsta', 'y'),
    2: ('albsta', 'b'),
    3: ('aldsta', 'r'),
    4: ('altsta', 'r'),
    5: ('altsta', 'y'),
    6: ('ascsta', 'p'),
    7: ('aucsta', 'g'),
    8: ('aucsta', 't'),
    9: ('balsta', 't'),
    10: ('bansta', 'r'),
    11: ('baysta', 'b'),
    12: ('beesta', 'r'),
    13: ('beesta', 'y'),
    14: ('bbrsta', 'g'),
    15: ('bwrsta', 'g'),
    16: ('betsta', 'r'),
    17: ('binsta', 'b'),
    18: ('birsta', 'b'),
    19: ('parsta', 'r'),
    20: ('parsta', 'b'),
    21: ('parsta', 'y'),
    22: ('bdlsta', 'b'),
    23: ('bvlsta', 'g'),
    24: ('bowsta', 'r'),
    25: ('bowsta', 'g'),
    26: ('bowsta', 'b'),
    27: ('bowsta', 'y'),
    28: ('bowsta', 'p'),
    29: ('bowsta', 't'),
    30: ('brasta', 't'),
    31: ('bunsta', 'g'),
    32: ('brdsta', 'b'),
    33: ('bursta', 'g'),
    34: ('cabstn', 'g'),
    35: ('cansta', 'b'),
    36: ('cassta', 't'),
    37: ('censta', 'r'),
    38: ('censta', 'g'),
    39: ('censta', 'b'),
    40: ('censta', 'y'),
    41: ('censta', 'p'),
    42: ('censta', 't'),
    43: ('chesta', 't'),
    44: ('chesta', 'g'),
    45: ('clasta', 'p'),
    46: ('clesta', 'b'),
    47: ('cmrstn', 'y'),
    48: ('cppsta', 'r'),
    49: ('crnsta', 'g'),
    50: ('crysta', 'g'),
    51: ('coosta', 'b'),
    52: ('corsta', 'g'),
    53: ('corsta', 't'),
    54: ('daksta', 'g'),
    55: ('darsta', 'g'),
    56: ('darsta', 't'),
    57: ('deasta', 'b'),
    58: ('dinsta', 'g'),
    59: ('domsta', 'y'),
    60: ('dbnsta', 'p'),
    61: ('dupsta', 'r'),
    62: ('egjsta', 'g'),
    63: ('egjsta', 'b'),
    64: ('egjsta', 'y'),
    65: ('egjsta', 'p'),
    66: ('egjsta', 't'),
    67: ('eassta', 'g'),
    68: ('ebbsta', 'g'),
    69: ('edesta', 'r'),
    70: ('elmsta', 'g'),
    71: ('enosta', 'r'),
    72: ('eudsta', 'g'),
    73: ('eumsta', 'g'),
    74: ('faista', 'r'),
    75: ('fersta', 'r'),
    76: ('forsta', 'r'),
    77: ('forsta', 'g'),
    78: ('forsta', 'b'),
    79: ('forsta', 'y'),
    80: ('forsta', 'p'),
    81: ('forsta', 't'),
    82: ('frusta', 'r'),
    83: ('gaista', 'g'),
    84: ('gaysta', 'r'),
    85: ('geesta', 't'),
    86: ('gmtsta', 'g'),
    87: ('goosta', 'g'),
    88: ('grasta', 'g'),
    89: ('grasta', 't'),
    90: ('grosta', 'r'),
    91: ('gymsta', 'g'),
    92: ('helsta', 'y'),
    93: ('hemsta', 'b'),
    94: ('hensta', 'p'),
    95: ('holsta', 'r'),
    96: ('indsta', 'g'),
    97: ('indsta', 't'),
    98: ('intsta', 'y'),
    99: ('ipssta', 'g'),
    100: ('kalsta', 't'),
    101: ('karsta', 'g'),
    102: ('kepsta', 'r'),
    103: ('kgtsta', 'r'),
    104: ('kprsta', 't'),
    105: ('kursta', 'r'),
    106: ('lansta', 'g'),
    107: ('lawsta', 't'),
    108: ('linsta', 'b'),
    109: ('logsta', 'r'),
    110: ('logsta', 'y'),
    111: ('lotsta', 'b'),
    112: ('mhesta', 't'),
    113: ('mahsta', 't'),
    114: ('mansta', 'b'),
    115: ('milsta', 'g'),
    116: ('milsta', 't'),
    117: ('mitsta', 'r'),
    118: ('molsta', 'g'),
    119: ('moosta', 'r'),
    120: ('myesta', 'g'),
    121: ('mgssta', 'b'),
    122: ('mursta', 'b'),
    123: ('mudsta', 't'),
    124: ('namsta', 'g'),
    125: ('narsta', 'g'),
    126: ('nrgsta', 'y'),
    127: ('newsta', 'r'),
    128: ('npksta', 'b'),
    129: ('nobsta', 'b'),
    130: ('norsta', 'g'),
    131: ('norsta', 'b'),
    132: ('norsta', 't'),
    133: ('nudsta', 'b'),
    134: ('nunsta', 'b'),
    135: ('omesta', 'y'),
    136: ('ormsta', 'b'),
    137: ('oxfsta', 'r'),
    138: ('oxlsta', 'g'),
    139: ('oxlsta', 't'),
    140: ('palsta', 'g'),
    141: ('petsta', 'g'),
    142: ('petsta', 't'),
    143: ('pimsta', 'y'),
    144: ('pomsta', 'g'),
    145: ('redsta', 'g'),
    146: ('ricsta', 't'),
    147: ('rivsta', 'g'),
    148: ('rbnsta', 'y'),
    149: ('rocsta', 'r'),
    150: ('romsta', 'r'),
    151: ('romsta', 'g'),
    152: ('romsta', 'b'),
    153: ('romsta', 'y'),
    154: ('romsta', 'p'),
    155: ('romsta', 't'),
    156: ('rossta', 'g'),
    157: ('rotsta', 't'),
    158: ('runsta', 'r'),
    159: ('sgtsta', 'b'),
    160: ('shesta', 'g'),
    161: ('shesta', 't'),
    162: ('shnsta', 'b'),
    163: ('sbasta', 'r'),
    164: ('sbasta', 'b'),
    165: ('sbasta', 'y'),
    166: ('sousta', 'r'),
    167: ('sousta', 'b'),
    168: ('sousta', 'y'),
    169: ('spcsta', 't'),
    170: ('sprsta', 't'),
    171: ('strsta', 't'),
    172: ('sunsta', 'r'),
    173: ('snssta', 't'),
    174: ('tarsta', 'g'),
    175: ('tarsta', 't'),
    176: ('thasta', 'g'),
    177: ('thmsta', 'g'),
    178: ('thosta', 'b'),
    179: ('tomsta', 'b'),
    180: ('twgsta', 'g'),
    181: ('twgsta', 't'),
    182: ('trvsta', 'g'),
    183: ('trista', 'r'),
    184: ('varsta', 'y'),
    185: ('virsta', 't'),
    186: ('wacsta', 'g'),
    187: ('walsta', 'g'),
    188: ('welsta', 'b'),
    189: ('wilsta', 'r'),
    190: ('winsta', 'r'),
    191: ('wdrsta', 'r'),
    192: ('wolsta', 'p'),
    193: ('wolsta', 'y'),
    194: ('wolsta', 'b'),
    195: ('wbysta', 'g'),
    196: ('wulsta', 'g'),
    197: ('wynsta', 'b'),
    198: ('wyhsta', 'b'),
    199: ('wnmsta', 'b'),
    200: ('yansta', 'g'),
    201: ('yeesta', 'r'),
    202: ('yersta', 'r'),
    203: ('zllsta', 't'),
}

# Reverse lookup: (station_id, colour) -> LED index
COMBO_TO_LED = {v: k for k, v in LEDS.items()}

# Stop ID to parent station mapping
STOP_TO_STATION = {
    '600000': 'bowsta', '600002': 'bowsta', '600005': 'bowsta',
    '600006': 'sbasta', '600007': 'bowsta', '600010': 'forsta', '600011': 'forsta',
    '600012': 'sousta', '600013': 'forsta', '600014': 'forsta', '600016': 'censta',
    '600017': 'censta', '600018': 'censta', '600019': 'censta', '600020': 'censta',
    '600024': 'censta', '600028': 'romsta', '600029': 'romsta', '600030': 'romsta',
    '600033': 'romsta', '600034': 'romsta', '600036': 'romsta', '600038': 'romsta',
    '600051': 'dupsta', '600052': 'faista', '600053': 'yersta', '600054': 'yeesta',
    '600085': 'parsta', '600087': 'sprsta', '600088': 'sprsta', '600089': 'spcsta',
    '600090': 'spcsta', '600117': 'varsta', '600118': 'rbnsta', '600119': 'helsta',
    '600120': 'nrgsta', '600185': 'nrgsta', '600186': 'sousta', '600187': 'sousta',
    '600188': 'sbasta', '600189': 'sbasta', '600190': 'parsta', '600191': 'parsta',
    '600192': 'parsta', '600193': 'dupsta', '600194': 'faista', '600195': 'yersta',
    '600196': 'yeesta', '600197': 'moosta', '600198': 'moosta', '600199': 'rocsta',
    '600200': 'rocsta', '600203': 'cppsta', '600204': 'cppsta', '600205': 'cppsta',
    '600206': 'bansta', '600207': 'bansta', '600208': 'bansta', '600209': 'sunsta',
    '600210': 'sunsta', '600211': 'sunsta', '600212': 'altsta', '600213': 'altsta',
    '600214': 'altsta', '600215': 'runsta', '600216': 'runsta', '600217': 'runsta',
    '600218': 'frusta', '600219': 'frusta', '600220': 'frusta', '600221': 'kursta',
    '600222': 'kursta', '600223': 'kursta', '600224': 'trista', '600225': 'trista',
    '600226': 'wdrsta', '600227': 'wdrsta', '600228': 'kgtsta', '600229': 'kgtsta',
    '600230': 'logsta', '600231': 'logsta', '600232': 'betsta', '600233': 'betsta',
    '600234': 'betsta', '600235': 'edesta', '600236': 'edesta', '600237': 'holsta',
    '600238': 'holsta', '600239': 'beesta', '600240': 'beesta', '600241': 'omesta',
    '600242': 'omesta', '600243': 'cmrstn', '600244': 'cmrstn', '600245': 'helsta',
    '600246': 'rbnsta', '600247': 'varsta', '600248': 'brdsta', '600249': 'brdsta',
    '600250': 'coosta', '600251': 'coosta', '600252': 'npksta', '600253': 'npksta',
    '600254': 'mgssta', '600255': 'mgssta', '600256': 'cansta', '600257': 'cansta',
    '600258': 'mursta', '600259': 'mursta', '600260': 'hemsta', '600261': 'hemsta',
    '600262': 'linsta', '600263': 'linsta', '600264': 'wyhsta', '600265': 'wyhsta',
    '600266': 'wnmsta', '600267': 'wnmsta', '600269': 'lotsta', '600270': 'lotsta',
    '600271': 'thosta', '600272': 'thosta', '600273': 'birsta', '600274': 'welsta',
    '600275': 'welsta', '600276': 'ormsta', '600277': 'clesta', '600278': 'clesta',
    '600279': 'milsta', '600280': 'milsta', '600281': 'milsta', '600282': 'milsta',
    '600283': 'aucsta', '600284': 'aucsta', '600285': 'aucsta', '600286': 'aucsta',
    '600287': 'twgsta', '600288': 'twgsta', '600289': 'twgsta', '600290': 'twgsta',
    '600291': 'tarsta', '600292': 'tarsta', '600293': 'tarsta', '600294': 'tarsta',
    '600295': 'indsta', '600296': 'indsta', '600297': 'indsta', '600298': 'indsta',
    '600299': 'chesta', '600300': 'chesta', '600301': 'chesta', '600302': 'chesta',
    '600303': 'grasta', '600304': 'grasta', '600305': 'grasta', '600306': 'grasta',
    '600309': 'shesta', '600310': 'shesta', '600311': 'shesta', '600312': 'shesta',
    '600314': 'corsta', '600316': 'corsta', '600317': 'corsta', '600318': 'oxlsta',
    '600319': 'oxlsta', '600320': 'oxlsta', '600321': 'darsta', '600322': 'darsta',
    '600323': 'darsta', '600324': 'darsta', '600325': 'ricsta', '600326': 'ricsta',
    '600327': 'wacsta', '600328': 'wacsta', '600329': 'gaista', '600330': 'gaista',
    '600331': 'goosta', '600332': 'goosta', '600333': 'redsta', '600334': 'redsta',
    '600335': 'rivsta', '600336': 'rivsta', '600337': 'dinsta', '600338': 'dinsta',
    '600339': 'ebbsta', '600340': 'ebbsta', '600341': 'bunsta', '600342': 'bunsta',
    '600343': 'bvlsta', '600344': 'bvlsta', '600345': 'eassta', '600346': 'eassta',
    '600347': 'ipssta', '600348': 'ipssta', '600349': 'ipssta', '600350': 'ipssta',
    '600351': 'thmsta', '600352': 'thmsta', '600353': 'wulsta', '600354': 'wulsta',
    '600355': 'karsta', '600356': 'karsta', '600358': 'walsta', '600359': 'walsta',
    '600360': 'thasta', '600361': 'thasta', '600362': 'rossta', '600363': 'rossta',
    '600365': 'albsta', '600366': 'albsta', '600367': 'albsta', '600368': 'albsta',
    '600369': 'winsta', '600370': 'winsta', '600371': 'wilsta', '600372': 'wilsta',
    '600373': 'newsta', '600374': 'newsta', '600375': 'aldsta', '600376': 'aldsta',
    '600377': 'enosta', '600378': 'enosta', '600379': 'gaysta', '600380': 'gaysta',
    '600381': 'mitsta', '600382': 'mitsta', '600383': 'oxfsta', '600384': 'oxfsta',
    '600385': 'grosta', '600386': 'grosta', '600387': 'kepsta', '600388': 'kepsta',
    '600389': 'fersta', '600390': 'fersta', '600391': 'wolsta', '600392': 'wolsta',
    '600393': 'wolsta', '600394': 'wolsta', '600395': 'egjsta', '600396': 'egjsta',
    '600397': 'tomsta', '600398': 'tomsta', '600399': 'tomsta', '600400': 'tomsta',
    '600401': 'egjsta', '600402': 'egjsta', '600403': 'nunsta', '600404': 'nunsta',
    '600405': 'nunsta', '600406': 'nunsta', '600407': 'norsta', '600408': 'norsta',
    '600409': 'norsta', '600410': 'norsta', '600411': 'binsta', '600412': 'binsta',
    '600413': 'baysta', '600414': 'baysta', '600415': 'nudsta', '600416': 'nudsta',
    '600417': 'bdlsta', '600418': 'bdlsta', '600419': 'nobsta', '600420': 'nobsta',
    '600421': 'deasta', '600422': 'deasta', '600423': 'sgtsta', '600424': 'sgtsta',
    '600426': 'intsta', '600427': 'intsta', '600428': 'domsta', '600429': 'domsta',
    '600430': 'clasta', '600432': 'hensta', '600433': 'ascsta', '600435': 'dbnsta',
    '600437': 'virsta', '600438': 'virsta', '600439': 'virsta', '600440': 'snssta',
    '600441': 'snssta', '600442': 'snssta', '600443': 'geesta', '600444': 'geesta',
    '600445': 'geesta', '600446': 'zllsta', '600447': 'zllsta', '600448': 'zllsta',
    '600449': 'cassta', '600450': 'cassta', '600451': 'cassta', '600452': 'balsta',
    '600453': 'balsta', '600454': 'balsta', '600455': 'strsta', '600456': 'strsta',
    '600457': 'strsta', '600458': 'brasta', '600459': 'brasta', '600460': 'brasta',
    '600461': 'lawsta', '600462': 'lawsta', '600463': 'lawsta', '600464': 'petsta',
    '600465': 'petsta', '600466': 'petsta', '600467': 'daksta', '600468': 'daksta',
    '600469': 'narsta', '600471': 'narsta', '600472': 'bursta', '600473': 'bursta',
    '600474': 'myesta', '600475': 'myesta', '600476': 'cabstn', '600477': 'cabstn',
    '600478': 'cabstn', '600479': 'elmsta', '600480': 'elmsta', '600481': 'bbrsta',
    '600482': 'bbrsta', '600483': 'gmtsta', '600484': 'gmtsta', '600485': 'bwrsta',
    '600486': 'bwrsta', '600487': 'lansta', '600488': 'lansta', '600489': 'molsta',
    '600490': 'eudsta', '600491': 'palsta', '600492': 'wbysta', '600493': 'namsta',
    '600494': 'yansta', '600495': 'eumsta', '600496': 'crysta', '600497': 'pomsta',
    '600498': 'crnsta', '600499': 'trvsta', '600500': 'gymsta', '600627': 'petsta',
    '600628': 'wynsta', '600629': 'wynsta', '600630': 'mansta', '600631': 'mansta',
    '600632': 'namsta', '600633': 'kprsta', '600634': 'kprsta', '600635': 'rotsta',
    '600636': 'rotsta', '600637': 'mhesta', '600638': 'mhesta', '600639': 'mahsta',
    '600640': 'mahsta', '600641': 'mudsta', '600642': 'mudsta', '600643': 'kalsta',
    '600644': 'kalsta', '600645': 'petsta', '600691': 'pimsta', '600692': 'pimsta',
    '600836': 'helsta', '600837': 'helsta',
}

# LED state: list of 204 values (0 or 1)
led_state = [0] * 204


def get_colour(route_id):
    """Extract colour letter from route_id."""
    if not route_id or len(route_id) < 4:
        return None
    
    prefix = route_id[:2]
    if prefix == 'BR':
        prefix = route_id[2:4]
    
    return LINES.get(prefix)


def get_led_index(stop_id, route_id):
    """Get LED index from stop_id and route_id."""
    station_id = STOP_TO_STATION.get(stop_id)
    colour = get_colour(route_id)
    
    if station_id and colour:
        return COMBO_TO_LED.get((station_id, colour))
    return None


def update():
    """Fetch train positions and update LED state."""
    global led_state
    
    url = "https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions/Rail"
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            return
    except requests.RequestException:
        return
    
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(response.content)
    
    # Clear all LEDs
    led_state = [0] * 204
    
    # Process each train
    for entity in feed.entity:
        if not entity.HasField('vehicle'):
            continue
        
        v = entity.vehicle
        route_id = v.trip.route_id if v.trip.HasField('route_id') else None
        stop_id = v.stop_id if v.HasField('stop_id') else None
        
        led_index = get_led_index(stop_id, route_id)
        
        if led_index is not None:
            led_state[led_index] = 1


def get_led_state():
    """Return the current LED state as a list of 0s and 1s."""
    return led_state


def get_led_string():
    """Return the current LED state as a string of 0s and 1s."""
    return ''.join(str(x) for x in led_state)


if __name__ == "__main__":
    import time
    
    while True:
        update()
        
        # Print as a string of 0s and 1s
        print(get_led_string())
        
        # Or print with more detail:
        active_leds = [i for i, v in enumerate(led_state) if v == 1]
        print(f"Active LEDs ({len(active_leds)}): {active_leds}")
        
        # Print active LED details
        for led_idx in active_leds:
            station, colour = LEDS[led_idx]
            print(f"  LED {led_idx}: {station} ({colour})")
        
        print("-" * 50)
        time.sleep(30)