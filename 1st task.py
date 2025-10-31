import csv
import uuid
import os
import sys
from datetime import datetime
from collections import defaultdict, deque
import networkx as nx
import matplotlib.pyplot as plt


LINES_DATA = {
    "Red": [
        "Miyapur", "JNTU College", "KPHB Colony", "Kukatpally", "Balanagar", "Moosapet",
        "Bharat Nagar", "Erragadda", "ESI Hospital", "SR Nagar", "Ameerpet", "Panjagutta",
        "Irrum Manzil", "Khairatabad", "Lakdi-ka-pul", "Assembly", "Nampally",
        "Gandhi Bhavan", "Osmania Medical College", "MGBS", "Malakpet", "New Market",
        "Musarambagh", "Dilsukhnagar", "Chaitanyapuri", "Victoria Memorial", "LB Nagar"
    ],
    "Blue": [
        "Nagole", "Uppal", "Stadium", "NGRI", "Habsiguda", "Tarnaka", "Mettuguda",
        "Secunderabad East", "Parade Ground", "Paradise", "Rasoolpura", "Prakash Nagar",
        "Begumpet", "Ameerpet", "Madhura Nagar", "Yusufguda", "Road No 5 Jubilee Hills",
        "Jubilee Hills Check Post", "Peddamma Gudi", "Madhapur", "Durgam Cheruvu",
        "Hitec City", "Raidurg"
    ],
    "Green": [
        "JBS Parade Ground", "Parade Ground", "Secunderabad West", "Gandhi Hospital",
        "Musheerabad", "RTC X Roads", "Chikkadpally", "Narayanaguda", "Sultan Bazaar",
        "MGBS", "Osmania Medical College", "Gandhi Bhavan", "Nampally"
    ]
}

INTERSECTIONS = {
    "Ameerpet": ["Red", "Blue"],
    "MGBS": ["Red", "Green"],
    "Parade Ground": ["Blue", "Green"]
}

FARE_PER_STATION = 10

class Station:
    def __init__(self, name, line):
        self.name = name
        self.line = line

    def to_csv_row(self):
        return [self.name, self.line]


class Line:
    def __init__(self, name, stations):
        self.name = name
        self.stations = stations

    def to_csv_row(self):
        return [self.name, " -> ".join(self.stations)]


class Ticket:
    def __init__(self, from_station, to_station, route, fare):
        self.ticket_id = f"HYD{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:3].upper()}"
        self.from_station = from_station
        self.to_station = to_station
        self.route = route
        self.fare = fare
        self.timestamp = datetime.now().strftime("%d-%b-%Y %H:%M:%S")

    def to_dict(self):
        return {
            "Ticket_ID": self.ticket_id,
            "From": self.from_station,
            "To": self.to_station,
            "Stations_Crossed": len(self.route) - 1,
            "Fare": self.fare,
            "Route": " -> ".join(self.route),
            "Timestamp": self.timestamp
        }


class HyderabadMetro:
    def __init__(self):
        self.lines = {}
        self.stations = {}
        self.graph = defaultdict(set)
        self.tickets_file = "ticket_data.csv"
        self.LINE_COLORS_MAP = {
            "Red": "red",
            "Blue": "blue",
            "Green": "green"
        }
        self.load_data()
        self.ensure_csvs_exist()
        self.G = self.create_networkx_graph()

    def load_data(self):
        for line_name, stations in LINES_DATA.items():
            self.lines[line_name] = Line(line_name, stations)
            for i, s in enumerate(stations):
                self.stations[s] = Station(s, line_name)
                if i > 0:
                    prev = stations[i - 1]
                    self.graph[prev].add(s)
                    self.graph[s].add(prev)
    
    def create_networkx_graph(self):
        """Initializes and returns a NetworkX Graph from self.graph."""
        G = nx.Graph(self.graph)
        return G

    def ensure_csvs_exist(self):
        """Create all CSV files if they don't exist"""
        if not os.path.exists("lines.csv"):
            with open("lines.csv", "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["Line", "Stations"])
                for line in self.lines.values():
                    writer.writerow(line.to_csv_row())

        if not os.path.exists("stations.csv"):
            with open("stations.csv", "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["Station", "Line"])
                for s in self.stations.values():
                    writer.writerow(s.to_csv_row())

        if not os.path.exists(self.tickets_file):
            with open(self.tickets_file, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=[
                    "Ticket_ID", "From", "To", "Stations_Crossed",
                    "Fare", "Route", "Timestamp"
                ])
                writer.writeheader()

    def find_route(self, start, end):
        visited = set([start])
        q = deque([[start]])
        while q:
            path = q.popleft()
            node = path[-1]
            if node == end:
                return path
            for neighbor in self.graph[node]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    new_path = list(path)
                    new_path.append(neighbor)
                    q.append(new_path)
        return None

    def calculate_fare(self, route):
        return (len(route) - 1) * FARE_PER_STATION

    def print_route_instructions(self, route):
        lines_used = []
        for i in range(len(route) - 1):
            a, b = route[i], route[i + 1]
            current_line = None
            for line, sts in LINES_DATA.items():
                if a in sts and b in sts:
                    current_line = line
                    break
            if current_line:
                lines_used.append(current_line)

        if lines_used:
            lines_used_simplified = [lines_used[0]]
            for line in lines_used[1:]:
                if line != lines_used_simplified[-1]:
                    lines_used_simplified.append(line)
        else:
            lines_used_simplified = []

        print("\nJourney Instructions:")
        if not lines_used_simplified:
            print(" - Error determining line, but route found.")
            return

        print(f" - Board from {route[0]} on the {lines_used_simplified[0]} Line.")

        if len(lines_used_simplified) > 1:
            for i in range(1, len(lines_used_simplified)):
                prev_line = lines_used_simplified[i - 1]
                next_line = lines_used_simplified[i]

                interchange_station = None

                for station_name in route:
                    if station_name in INTERSECTIONS and set(INTERSECTIONS[station_name]) >= {prev_line, next_line}:
                        try:
                            start_index = route.index(station_name)
                            if lines_used[start_index - 1] == prev_line and lines_used[start_index] == next_line:
                                interchange_station = station_name
                                break
                        except:
                            interchange_station = station_name
                            break

                if interchange_station:
                    print(f" - Change at **{interchange_station}** to the **{next_line}** Line.")
                else:
                    print(f" - Change line to the **{next_line}** Line (Interchange station not explicitly identified).")

        print(f" - Disembark at {route[-1]}.\n")

    def purchase_ticket(self, start, end):
        if start not in self.stations or end not in self.stations:
            print("\nInvalid station name entered.")
            return

        route = self.find_route(start, end)
        if not route:
            print("\nNo valid route found between the stations.")
            return

        fare = self.calculate_fare(route)
        ticket = Ticket(start, end, route, fare)

        fieldnames = [
            "Ticket_ID", "From", "To", "Stations_Crossed", "Fare", "Route", "Timestamp"
        ]

        write_header = not os.path.exists(self.tickets_file) or os.path.getsize(self.tickets_file) == 0

        with open(self.tickets_file, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if write_header:
                writer.writeheader()

            writer.writerow(ticket.to_dict())

        print("\n🎫 Ticket successfully generated!")
        print(f"Ticket ID: {ticket.ticket_id}")
        print(f"Date & Time: {ticket.timestamp}")
        print(f"From: {start}")
        print(f"To: {end}")
        print(f"Stations Crossed: {len(route) - 1}")
        print(f"Fare: ₹{fare}")
        self.print_route_instructions(route)

    def show_stations(self):
        """Prints stations organized by line name."""
        print("\nAvailable Stations (Line Wise):")
        total_stations = 0
        
        for line_name, stations_list in LINES_DATA.items():
            print(f"\n--- {line_name} Line ---")
            for station in stations_list:
                marker = " (Interchange)" if station in INTERSECTIONS else ""
                print(f" - {station}{marker}")
                total_stations += 1 
                
        unique_stations = len(self.stations)
        print(f"\nTotal: {unique_stations} unique stations\n")

    def show_tickets(self):
        print("\nAll Booked Tickets:")
        if not os.path.exists(self.tickets_file) or os.path.getsize(self.tickets_file) == 0:
            print("No tickets booked yet.\n")
            return

        with open(self.tickets_file, "r") as f:
            reader = csv.DictReader(f)
            data = list(reader)

            if not data:
                print("No tickets booked yet.\n")
                return

            for t in data:
                print(f"**{t['Ticket_ID']}** | {t['From']} → {t['To']} | **₹{t['Fare']}** | {t['Timestamp']}")
        print()

    def generate_metro_map_graph(self):
        """Generates and displays a graph of the metro network with line colors."""
        print("\nGenerating Metro Network Graph...")
        
        plt.figure(figsize=(18, 12))
        
        pos = nx.spring_layout(self.G, k=0.15, iterations=50, seed=42) 
        
        for line_name, stations in LINES_DATA.items():
            color = self.LINE_COLORS_MAP.get(line_name, 'black')
            line_edges = []
            
            for i in range(len(stations) - 1):
                u, v = stations[i], stations[i+1]
                if v in self.graph.get(u, set()): 
                    line_edges.append((u, v))

            nx.draw_networkx_edges(
                self.G, pos, edgelist=line_edges, width=3.0, alpha=0.7, 
                edge_color=color, label=f"{line_name} Line"
            )

        node_colors = []
        for node in self.G.nodes():
            if node in INTERSECTIONS:
                node_colors.append('gold') 
            else:
                node_colors.append('skyblue')
        
        nx.draw_networkx_nodes(
            self.G, pos, node_color=node_colors, node_size=700, alpha=0.9, linewidths=1.5, edgecolors='black'
        )
        
        nx.draw_networkx_labels(
            self.G, pos, font_size=8, font_family='sans-serif', font_weight='bold'
        )

        plt.title("Hyderabad Metro Network Map (Line Color Separation)", fontsize=16)
        plt.legend()
        plt.axis('off')
        plt.show()
        print("Graph generation complete. A new window should display the map.")


    def run(self):
        while True:
            print("\n=== Hyderabad Metro ===")
            print("1) Show all stations")
            print("2) Find route and purchase ticket")
            print("3) View all booked tickets")
            print("4) Exit")
            print("5) Show Metro Map Graph 🗺️")

            choice = input("\nPlease enter your choice (1–5): ").strip()
            if choice == "1":
                self.show_stations()
            elif choice == "2":
                start = input("\nPlease enter your boarding station: ").strip()
                end = input("Please enter your destination station: ").strip()
                self.purchase_ticket(start, end)
            elif choice == "3":
                self.show_tickets()
            elif choice == "4":
                print("\nThank you for using the Hyderabad Metro system. Have a pleasant journey!\n")
                sys.exit(0)
            elif choice == "5":
                self.generate_metro_map_graph()
            else:
                print("\nInvalid option. Please select a valid choice (1–5).")



if __name__ == "__main__":
    metro = HyderabadMetro()
    metro.run()