import os
import urllib.parse

import requests


ROUTE_URL = "https://graphhopper.com/api/1/route?"
VALID_PROFILES = ["car", "bike", "foot"]
API_KEY = os.getenv(
    "GRAPHHOPPER_API_KEY", "7c4db179-de5c-4326-b4d1-b0dcc3016ff6"
)


def safe_input(prompt):
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return "q"


def geocoding(location, key):
    location = location.strip()

    while location == "":
        location = safe_input("Enter the location again: ")
        if location == "quit" or location == "q":
            return 0, "null", "null", "q"

    geocode_url = "https://graphhopper.com/api/1/geocode?"
    url = geocode_url + urllib.parse.urlencode(
        {"q": location, "limit": "1", "key": key}
    )

    try:
        replydata = requests.get(url, timeout=30)
        json_data = replydata.json()
    except requests.RequestException as exc:
        print("Geocode API request failed: " + str(exc))
        return 0, "null", "null", location
    except ValueError:
        print("Geocode API returned invalid JSON.")
        return 0, "null", "null", location

    json_status = replydata.status_code

    if json_status == 200 and len(json_data.get("hits", [])) != 0:
        hit = json_data["hits"][0]
        lat = hit["point"]["lat"]
        lng = hit["point"]["lng"]
        name = hit.get("name", location)
        value = hit.get("osm_value", "unknown")
        country = hit.get("country", "")
        state = hit.get("state", "")

        if len(state) != 0 and len(country) != 0:
            new_loc = name + ", " + state + ", " + country
        elif len(state) != 0:
            new_loc = name + ", " + state
        elif len(country) != 0:
            new_loc = name + ", " + country
        else:
            new_loc = name

        print(
            "Geocoding API URL for "
            + new_loc
            + " (Location Type: "
            + value
            + ")\n"
            + url
        )
    else:
        lat = "null"
        lng = "null"
        new_loc = location
        if json_status != 200:
            print(
                "Geocode API status: "
                + str(json_status)
                + "\nError message: "
                + json_data.get("message", "Unknown error")
            )
        else:
            print(
                "Geocode API status: 200\nError message: No matching location found for "
                + location
            )

    return json_status, lat, lng, new_loc


def route_request(orig, dest, vehicle, key):
    op = "&point=" + str(orig[1]) + "%2C" + str(orig[2])
    dp = "&point=" + str(dest[1]) + "%2C" + str(dest[2])
    params = urllib.parse.urlencode({"key": key, "profile": vehicle})
    paths_url = ROUTE_URL + params + op + dp

    try:
        replydata = requests.get(paths_url, timeout=30)
        paths_data = replydata.json()
    except requests.RequestException as exc:
        print("Routing API request failed: " + str(exc))
        return paths_url, 0, {}
    except ValueError:
        print("Routing API returned invalid JSON.")
        return paths_url, 0, {}

    return paths_url, replydata.status_code, paths_data


def main():
    while True:
        print("\n+++++++++++++++++++++++++++++++++++++++++++++")
        print("Vehicle profiles available on Graphhopper:")
        print("+++++++++++++++++++++++++++++++++++++++++++++")
        print("car, bike, foot")
        print("+++++++++++++++++++++++++++++++++++++++++++++")

        vehicle = safe_input("Enter a vehicle profile from the list above: ")
        if vehicle == "quit" or vehicle == "q":
            break
        elif vehicle not in VALID_PROFILES:
            vehicle = "car"
            print("No valid vehicle profile was entered. Using the car profile.")

        loc1 = safe_input("Starting Location: ")
        if loc1 == "quit" or loc1 == "q":
            break
        orig = geocoding(loc1, API_KEY)
        if orig[3] == "q":
            break

        loc2 = safe_input("Destination: ")
        if loc2 == "quit" or loc2 == "q":
            break
        dest = geocoding(loc2, API_KEY)
        if dest[3] == "q":
            break

        print("=================================================")
        if (
            orig[0] == 200
            and dest[0] == 200
            and orig[1] != "null"
            and dest[1] != "null"
        ):
            paths_url, paths_status, paths_data = route_request(
                orig, dest, vehicle, API_KEY
            )
            print("Routing API Status: " + str(paths_status) + "\nRouting API URL:\n" + paths_url)
            print("=================================================")
            print("Directions from " + orig[3] + " to " + dest[3] + " by " + vehicle)
            print("=================================================")

            if paths_status == 200:
                miles = (paths_data["paths"][0]["distance"]) / 1000 / 1.61
                km = (paths_data["paths"][0]["distance"]) / 1000
                sec = int(paths_data["paths"][0]["time"] / 1000 % 60)
                minute = int(paths_data["paths"][0]["time"] / 1000 / 60 % 60)
                hr = int(paths_data["paths"][0]["time"] / 1000 / 60 / 60)

                print("Distance Traveled: {0:.1f} miles / {1:.1f} km".format(miles, km))
                print("Trip Duration: {0:02d}:{1:02d}:{2:02d}".format(hr, minute, sec))
                print("=================================================")

                for each in range(len(paths_data["paths"][0]["instructions"])):
                    path = paths_data["paths"][0]["instructions"][each]["text"]
                    distance = paths_data["paths"][0]["instructions"][each]["distance"]
                    print(
                        "{0} ( {1:.1f} km / {2:.1f} miles )".format(
                            path, distance / 1000, distance / 1000 / 1.61
                        )
                    )
                print("=================================================")
            else:
                print("Error message: " + paths_data.get("message", "Unknown routing error"))
                print("*************************************************")
        else:
            print("Could not geocode one or both locations. Please try again.")
            print("*************************************************")


if __name__ == "__main__":
    main()
