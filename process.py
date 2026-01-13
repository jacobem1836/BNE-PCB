import requests
from google.transit import gtfs_realtime_pb2

# Line prefix to line name mapping
LINES = {
    # Ferny Grove/Beenleigh - RED
    'BN': 'RED',
    'FG': 'RED',
    
    # Springfield/Redcliffe Peninsula - LIGHT_BLUE
    'SP': 'LIGHT_BLUE',
    'RP': 'LIGHT_BLUE',
    
    # Cleveland/Shorncliffe - BLUE
    'CL': 'BLUE',
    'SH': 'BLUE',
    
    # Gold Coast/Airport - YELLOW
    'VL': 'YELLOW',
    'BD': 'YELLOW',
    
    # Rosewood/Ipswich/Caboolture/Sunshine Coast - GREEN
    'RW': 'GREEN',
    'IP': 'GREEN',
    'CA': 'GREEN',
    'GY': 'GREEN',
    'NA': 'GREEN',
    
    # City/Doomben - PURPLE
    'DB': 'PURPLE',
}

# Station definitions: station_id -> station_number
STATIONS = {
    'albsta': 0,
    'aldsta': 1,
    'altsta': 2,
    'ascsta': 3,
    'aucsta': 4,
    'balsta': 5,
    'bansta': 6,
    'baysta': 7,
    'beesta': 8,
    'bbrsta': 9,
    'bwrsta': 10,
    'betsta': 11,
    'binsta': 12,
    'birsta': 13,
    'parsta': 14,
    'bdlsta': 15,
    'bvlsta': 16,
    'bowsta': 17,
    'brasta': 18,
    'bunsta': 19,
    'brdsta': 20,
    'bursta': 21,
    'cabstn': 22,
    'cansta': 23,
    'cassta': 24,
    'censta': 25,
    'chesta': 26,
    'clasta': 27,
    'clesta': 28,
    'cmrstn': 29,
    'cppsta': 30,
    'crnsta': 31,
    'crysta': 32,
    'coosta': 33,
    'corsta': 34,
    'daksta': 35,
    'darsta': 36,
    'deasta': 37,
    'dinsta': 38,
    'domsta': 39,
    'dbnsta': 40,
    'dupsta': 41,
    'egjsta': 42,
    'eassta': 43,
    'ebbsta': 44,
    'edesta': 45,
    'elmsta': 46,
    'enosta': 47,
    'eudsta': 48,
    'eumsta': 49,
    'faista': 50,
    'fersta': 51,
    'forsta': 52,
    'frusta': 53,
    'gaista': 54,
    'gaysta': 55,
    'geesta': 56,
    'gmtsta': 57,
    'goosta': 58,
    'grasta': 59,
    'grosta': 60,
    'gymsta': 61,
    'helsta': 62,
    'hemsta': 63,
    'hensta': 64,
    'holsta': 65,
    'indsta': 66,
    'intsta': 67,
    'ipssta': 68,
    'kalsta': 69,
    'karsta': 70,
    'kepsta': 71,
    'kgtsta': 72,
    'kprsta': 73,
    'kursta': 74,
    'lansta': 75,
    'lawsta': 76,
    'linsta': 77,
    'logsta': 78,
    'lotsta': 79,
    'mhesta': 80,
    'mahsta': 81,
    'mansta': 82,
    'milsta': 83,
    'mitsta': 84,
    'molsta': 85,
    'moosta': 86,
    'myesta': 87,
    'mgssta': 88,
    'mursta': 89,
    'mudsta': 90,
    'namsta': 91,
    'narsta': 92,
    'nrgsta': 93,
    'newsta': 94,
    'npksta': 95,
    'nobsta': 96,
    'norsta': 97,
    'nudsta': 98,
    'nunsta': 99,
    'omesta': 100,
    'ormsta': 101,
    'oxfsta': 102,
    'oxlsta': 103,
    'palsta': 104,
    'petsta': 105,
    'pimsta': 106,
    'pomsta': 107,
    'redsta': 108,
    'ricsta': 109,
    'rivsta': 110,
    'rbnsta': 111,
    'rocsta': 112,
    'romsta': 113,
    'rossta': 114,
    'rotsta': 115,
    'runsta': 116,
    'sgtsta': 117,
    'shesta': 118,
    'shnsta': 119,
    'sbasta': 120,
    'sousta': 121,
    'spcsta': 122,
    'sprsta': 123,
    'strsta': 124,
    'sunsta': 125,
    'snssta': 126,
    'tarsta': 127,
    'thasta': 128,
    'thmsta': 129,
    'thosta': 130,
    'tomsta': 131,
    'twgsta': 132,
    'trvsta': 133,
    'trista': 134,
    'varsta': 135,
    'virsta': 136,
    'wacsta': 137,
    'walsta': 138,
    'welsta': 139,
    'wilsta': 140,
    'winsta': 141,
    'wdrsta': 142,
    'wolsta': 143,
    'wbysta': 144,
    'wulsta': 145,
    'wynsta': 146,
    'wyhsta': 147,
    'wnmsta': 148,
    'yansta': 149,
    'yeesta': 150,
    'yersta': 151,
    'zllsta': 152,
}

# Stop ID to parent station mapping (built from station_ids.txt)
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

# Current state: station_number -> set of active lines
station_state = {num: set() for num in STATIONS.values()}


def get_line(route_id):
    """Extract line from route_id."""
    if not route_id or len(route_id) < 4:
        return None
    
    prefix = route_id[:2]
    if prefix == 'BR':
        prefix = route_id[2:4]
    
    return LINES.get(prefix)


def get_station_number(stop_id):
    """Get station number from stop_id."""
    station_id = STOP_TO_STATION.get(stop_id)
    if station_id:
        return STATIONS.get(station_id)
    return None


def update():
    """Fetch train positions and update station state."""
    global station_state
    
    url = "https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions/Rail"
    
    response = requests.get(url, timeout=10)
    if response.status_code != 200:
        return
    
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(response.content)
    
    # Clear all stations
    for num in station_state:
        station_state[num] = set()
    
    # Process each train
    for entity in feed.entity:
        if not entity.HasField('vehicle'):
            continue
        
        v = entity.vehicle
        route_id = v.trip.route_id if v.trip.HasField('route_id') else None
        stop_id = v.stop_id if v.HasField('stop_id') else None
        
        station_num = get_station_number(stop_id)
        line = get_line(route_id)
        
        if station_num is not None and line:
            station_state[station_num].add(line)


def get_active_stations():
    """Return dict of station_number -> set of lines for stations with trains."""
    return {k: v for k, v in station_state.items() if v}


if __name__ == "__main__":
    import time
    
    # Reverse lookup for printing station names
    NUM_TO_NAME = {v: k for k, v in STATIONS.items()}
    
    while True:
        update()
        
        active = get_active_stations()
        print(f"\n--- {len(active)} stations with trains ---")
        for station_num, lines in sorted(active.items()):
            name = NUM_TO_NAME.get(station_num, 'unknown')
            print(f"{station_num:3d} ({name}): {', '.join(lines)}")
        
        time.sleep(30)