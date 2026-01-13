import csv

def filter_train_routes(input_file, output_file):
    """
    Filter routes.txt to only include train routes
    """

    with open(input_file, 'r', encoding='utf-8') as infile:
        reader = csv.reader(infile)
        header = next(reader)

        # find index of route_type column
        route_type_index = header.index('route_type')

        # filter rows where route_type is 2 (train line)
        filtered_rows = []
        for row in reader:
            route_type = row[route_type_index].lower()
            if '2' in route_type:
                filtered_rows.append(row)
    
    # write filtered data to output file
    with open (output_file, 'w', encoding='utf-8', newline='') as outfile:
        writer = csv.writer(outfile)
        writer.writerow(header)
        writer.writerows(filtered_rows)
    

if __name__ == "__main__":
    input_file = "routes.txt"
    output_file = "train_routes.txt"
    filter_train_routes(input_file, output_file)
    