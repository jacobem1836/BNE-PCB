# Define colour mapping from route_color to single letter
def get_colour_letter(route_color):
    colour_map = {
        'E31837': 'r',  # Red (Beenleigh, Ferny Grove)
        '008752': 'g',  # Green (Caboolture, Sunshine Coast, Ipswich)
        '00467F': 'b',  # Blue (Cleveland, Shorncliffe)
        '00447C': 'b',  # Blue (alternate)
        'FFC425': 'y',  # Yellow (Gold Coast, Airport)
        'A54399': 'p',  # Purple (Doomben)
        '1578BE': 't',  # Teal (Springfield, Redcliffe)
    }
    return colour_map.get(route_color, None)

# Load station_ids.txt - maps stop_id to parent station
def load_station_ids(filename):
    stop_to_station = {}
    with open(filename, 'r') as f:
        next(f)  # Skip header
        for line in f:
            if line.strip():
                parts = line.strip().split(',')
                stop_id = parts[0]
                parent_station = parts[9].replace('place_', '')  # Remove 'place_' prefix
                stop_to_station[stop_id] = parent_station
    return stop_to_station

# Load unique_stations.txt - maps (station, colour) to index
def load_unique_stations(filename):
    combo_to_index = {}
    with open(filename, 'r') as f:
        for line in f:
            if line.strip():
                parts = line.strip().split(',')
                index = int(parts[0])
                station = parts[1]
                colour = parts[2]
                combo_to_index[(station, colour)] = index
    return combo_to_index

# Load train_routes.txt - maps route_id to colour
def load_train_routes(filename):
    route_to_colour = {}
    with open(filename, 'r') as f:
        next(f)  # Skip header
        for line in f:
            if line.strip():
                parts = line.strip().split(',')
                route_id = parts[0]
                route_color = parts[6]
                colour_letter = get_colour_letter(route_color)
                if colour_letter:
                    route_to_colour[route_id] = colour_letter
    return route_to_colour

# Main lookup function
def get_station_line_combo(stop_id, route_id, stop_to_station, route_to_colour, combo_to_index):
    station = stop_to_station.get(stop_id)
    colour = route_to_colour.get(route_id)
    
    if station is None:
        return f"Error: stop_id {stop_id} not found"
    if colour is None:
        return f"Error: route_id {route_id} not found"
    
    combo = (station, colour)
    index = combo_to_index.get(combo)
    
    if index is None:
        return f"Error: combo {combo} not found"
    
    return index

# Load all data
stop_to_station = load_station_ids('station_ids.txt')
combo_to_index = load_unique_stations('unique_stations.txt')
route_to_colour = load_train_routes('train_routes.txt')

# Example usage
stop_id = '600016'  # Central station, platform 3
route_id = 'BRVL-4483'  # Brisbane City - Varsity Lakes (Gold Coast/Yellow)

result = get_station_line_combo(stop_id, route_id, stop_to_station, route_to_colour, combo_to_index)
print(f"Stop {stop_id} on route {route_id} = LED index {result}")