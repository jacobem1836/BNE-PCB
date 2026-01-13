import requests
from google.transit import gtfs_realtime_pb2

def get_train_positions():
    url = "https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions/Rail"
    response = requests.get(url)
    
    if response.status_code != 200:
        print(f"Error fetching data: {response.status_code}")
        return []
    
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(response.content)
    
    trains = []
    for entity in feed.entity:
        if entity.HasField('vehicle'):
            v = entity.vehicle
            trains.append({
                'id': v.vehicle.id,
                'lat': v.position.latitude,
                'lon': v.position.longitude,
                'route_id': v.trip.route_id,
                'trip_id': v.trip.trip_id,
                'stop_id': v.stop_id if v.stop_id else None,
                'current_status': v.current_status,
                'timestamp': v.timestamp
            })
    return trains

if __name__ == "__main__":
    trains = get_train_positions()
    print(f"Found {len(trains)} active trains\n")
    for train in trains[:10]:
        print(train)