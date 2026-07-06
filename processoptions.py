import requests
from google.transit import gtfs_realtime_pb2
import argparse

# Line prefix to colour letter mapping
LINES = {
    'BN': 'r', 'FG': 'r',           # Ferny Grove/Beenleigh - RED
    'SP': 't', 'RP': 't',           # Springfield/Redcliffe Peninsula - TEAL
    'CL': 'b', 'SH': 'b',           # Cleveland/Shorncliffe - BLUE
    'VL': 'y', 'BD': 'y',           # Gold Coast/Airport - YELLOW
    'RW': 'g', 'IP': 'g', 'CA': 'g', 'GY': 'g', 'NA': 'g',  # GREEN
    'DB': 'p',                       # Doomben - PURPLE
}

COLOUR_NAMES = {
    'r': 'RED', 'g': 'GREEN', 'b': 'BLUE', 
    'y': 'YELLOW', 'p': 'PURPLE', 't': 'TEAL'
}


def load_station_ids(filename='station_ids.txt'):
    """Load stop_id -> (station_id, station_name) mapping."""
    stop_to_station = {}
    station_names = {}
    
    with open(filename, 'r') as f:
        next(f)  # Skip header
        for line in f:
            if line.strip():
                parts = line.strip().split(',')
                stop_id = parts[0]
                stop_name = parts[2].strip('"').replace(' station', '').split(',')[0]
                parent_station = parts[9].replace('place_', '')
                stop_to_station[stop_id] = parent_station
                station_names[parent_station] = stop_name
    
    return stop_to_station, station_names


def load_unique_stations(filename='unique_stations.txt'):
    """Load LED index <-> (station_id, colour) mappings."""
    leds = {}
    combo_to_led = {}
    
    with open(filename, 'r') as f:
        for line in f:
            if line.strip():
                parts = line.strip().split(',')
                index = int(parts[0])
                station = parts[1]
                colour = parts[2]
                leds[index] = (station, colour)
                combo_to_led[(station, colour)] = index
    
    return leds, combo_to_led


# Load data from files
STOP_TO_STATION, STATION_NAMES = load_station_ids()
LEDS, COMBO_TO_LED = load_unique_stations()

# LED state
led_state = [0] * len(LEDS)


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
            return False
    except requests.RequestException:
        return False
    
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(response.content)
    
    # Clear all LEDs
    led_state = [0] * len(LEDS)
    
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
    
    return True


def get_led_state():
    """Return the current LED state as a list of 0s and 1s."""
    return led_state


def get_led_string():
    """Return the current LED state as a string of 0s and 1s."""
    return ''.join(str(x) for x in led_state)


def print_status(verbose=False):
    """Print current LED status."""
    active_leds = [i for i, v in enumerate(led_state) if v == 1]
    
    print(f"\nActive LEDs: {len(active_leds)}/{len(LEDS)}")
    
    if verbose:
        print(get_led_string())
        print()
        for led_idx in sorted(active_leds):
            station_id, colour = LEDS[led_idx]
            station_name = STATION_NAMES.get(station_id, station_id)
            colour_name = COLOUR_NAMES.get(colour, colour)
            print(f"  {led_idx:3d}: {station_name} ({station_id}) - {colour_name}")
    else:
        for led_idx in sorted(active_leds):
            station_id, colour = LEDS[led_idx]
            station_name = STATION_NAMES.get(station_id, station_id)
            print(f"  {led_idx:3d}: {station_name} [{colour}]")


if __name__ == "__main__":
    import time
    
    parser = argparse.ArgumentParser(description='Brisbane train LED tracker')
    parser.add_argument('-v', '--verbose', action='store_true', 
                        help='Show LED string and full details')
    parser.add_argument('-i', '--interval', type=int, default=30,
                        help='Update interval in seconds (default: 30)')
    parser.add_argument('-o', '--once', action='store_true',
                        help='Run once and exit')
    args = parser.parse_args()
    
    while True:
        if update():
            print_status(verbose=args.verbose)
        else:
            print("Failed to fetch data")
        
        if args.once:
            break
        
        print("-" * 50)
        time.sleep(args.interval)