import requests
import urllib.parse

route_url = "https://graphhopper.com/api/1/route?"
key = "bdc3d0e8-4670-41b7-be03-6409913655b8" # This is my Graphhopper API key
climatiq_url = "https://api.climatiq.io/data/v1/estimate"
climatiq_key = "0QW0RQH9AH0TF9W85HTGTGV4J4"
climatiq_activity_id = "passenger_vehicle-vehicle_type_car-fuel_source_na-engine_size_na-vehicle_age_na-vehicle_weight_na"
climatiq_data_version = "^32"

def geocoding (location, key):

    # PROMPT USER FOR INPUT
    while location == "":
        location = input("Enter the location again: ")
    
    # BUILD GRAPHOPPER GEOCODING REQUEST URL
    geocode_url = "https://graphhopper.com/api/1/geocode?"
    url = geocode_url + urllib.parse.urlencode({"q":location, "limit": "1", "key":key})

    # SEND GHOPPER REQUEST AND CONVERT JSON INTO PY DICTIONARY
    replydata = requests.get(url)
    json_data = replydata.json()
    json_status = replydata.status_code

    # IF VALID RESPONSE
    if json_status == 200 and len(json_data["hits"]) !=0:

        # EXTRACT LAT/LNG AND LOCATION NAME
        json_data = requests.get(url).json()
        lat=(json_data["hits"][0]["point"]["lat"])
        lng=(json_data["hits"][0]["point"]["lng"])
        name = json_data["hits"][0]["name"]
        value = json_data["hits"][0]["osm_value"]

        if "country" in json_data["hits"][0]:
            country = json_data["hits"][0]["country"]
        else:
            country=""

        if "countrycode" in json_data["hits"][0]:
            country_code = json_data["hits"][0]["countrycode"].upper()
        else:
            country_code=""

        if "state" in json_data["hits"][0]:
            state = json_data["hits"][0]["state"]
        else:
            state=""

        # BUILD READABLE LOCATION STRING
        if len(state) !=0 and len(country) !=0:
            new_loc = name + ", " + state + ", " + country
        elif len(state) !=0:
            new_loc = name + ", " + country
        else:
            new_loc = name
        print("Geocoding API URL for " + new_loc + " (Location Type: " + value + ")\n" + url)

    # FAILURE PROOFING
    else:
        lat="null"
        lng="null"
        new_loc=location
        country_code=""
        if json_status != 200:
            print("Geocode API status: " + str(json_status) + "\nError message: " + json_data["message"])
    return json_status,lat,lng,new_loc,country_code

def get_weather(lat, lon):
    headers = {"User-Agent": "Graphhopper-Weather-App"} # REQUIRED NWS HEADER

    # REQUEST TO CONVERT LAT/LNG INTO FORECAST URL
    point_url = f"https://api.weather.gov/points/{lat},{lon}"
    point_resp = requests.get(point_url, headers=headers)
    point_data = point_resp.json()

    # REQUEST FOR ACTUAL FORECAST DATA
    forecast_url = point_data["properties"]["forecast"]
    forecast_resp = requests.get(forecast_url, headers=headers)
    forecast_data = forecast_resp.json()

    return forecast_data["properties"]["periods"][0] # FORECAST

def get_carbon_impact(distance_km, country_code):
    headers = {"Authorization": "Bearer " + climatiq_key}
    payload = {
        "emission_factor": {
            "activity_id": climatiq_activity_id,
            "data_version": climatiq_data_version,
            "region_fallback": True
        },
        "parameters": {
            "distance": round(distance_km, 3),
            "distance_unit": "km"
        }
    }

    if country_code != "":
        payload["emission_factor"]["region"] = country_code

    carbon_resp = requests.post(climatiq_url, json=payload, headers=headers)
    carbon_data = carbon_resp.json()

    if carbon_resp.status_code == 200:
        return "{0:.2f} {1}CO2e".format(carbon_data["co2e"], carbon_data["co2e_unit"])
    return "Unavailable"

# MAIN LOOP
while True:

    # DISPLAY TRAVEL OPTIONS
    print("\n+++++++++++++++++++++++++++++++++++++++++++++")
    print("Vehicle profiles available on Graphhopper:")
    print("+++++++++++++++++++++++++++++++++++++++++++++")
    print("car, bike, foot")
    print("+++++++++++++++++++++++++++++++++++++++++++++")
    profile=["car", "bike", "foot"]
    vehicle = input("Enter a vehicle profile from the list above: ")

    # VALIDATE VEHICLE INPUT
    if vehicle == "quit" or vehicle == "q":
        break
    elif vehicle in profile:
        vehicle = vehicle
    else:
        vehicle = "car"
        print("No valid vehicle profile was entered. Using the car profile.")
    
    # GET START LOCATION
    loc1 = input("Starting Location: ")
    if loc1 == "quit" or loc1 == "q":
        break
    orig = geocoding(loc1, key)

    # GET END LOCATION
    loc2 = input("Destination: ")
    if loc2 == "quit" or loc2 == "q":
        break
    dest = geocoding(loc2, key)
    print("=================================================")

    # ATTEMPT TO ROUTE IF BOTH GEOCODES ARE SUCCESSFUL
    if orig[0] == 200 and dest[0] == 200:

        # CALC ROUTE FROM ORIG TO DEST
        op="&point="+str(orig[1])+"%2C"+str(orig[2])
        dp="&point="+str(dest[1])+"%2C"+str(dest[2])
        paths_url = route_url + urllib.parse.urlencode({"key":key, "vehicle":vehicle}) + op + dp
        paths_status = requests.get(paths_url).status_code
        paths_data = requests.get(paths_url).json()
        print("Routing API Status: " + str(paths_status) + "\nRouting API URL:\n" + paths_url)
    print("=================================================")
    print("Directions from " + orig[3] + " to " + dest[3] + " by " + vehicle)
    print("=================================================")
    if paths_status == 200:

        # WEATHER FOR START
        start_weather = get_weather(orig[1], orig[2])
        print("Weather in " + orig[3] + ":")
        print(start_weather["shortForecast"], f"{start_weather['temperature']}°{start_weather['temperatureUnit']}")
        print("-------------------------------------------------")

        # WEATHER FOR DESTINATION
        end_weather = get_weather(dest[1], dest[2])
        print("Weather at " + dest[3] + ":")
        print(end_weather["shortForecast"], f"{end_weather['temperature']}°{end_weather['temperatureUnit']}")
        print("-------------------------------------------------")

        if vehicle == "car":
            carbon_impact = get_carbon_impact((paths_data["paths"][0]["distance"])/1000, orig[4])
            print("Carbon Impact Estimate:", carbon_impact)
            print("-------------------------------------------------")

        # CALC DISTANCE AND DURATION FOR PATH
        miles = (paths_data["paths"][0]["distance"])/1000/1.61
        km = (paths_data["paths"][0]["distance"])/1000
        sec = int(paths_data["paths"][0]["time"]/1000%60)
        min = int(paths_data["paths"][0]["time"]/1000/60%60)
        hr = int(paths_data["paths"][0]["time"]/1000/60/60)
        print("Distance Traveled: {0:.1f} miles / {1:.1f} km".format(miles, km))
        print("Trip Duration: {0:02d}:{1:02d}:{2:02d}".format(hr, min, sec))
        print("=================================================")

        # PRINT THE PATH STEP BY STEP
        for each in range(len(paths_data["paths"][0]["instructions"])):
            path = paths_data["paths"][0]["instructions"][each]["text"]
            distance = paths_data["paths"][0]["instructions"][each]["distance"]
            print("{0} ( {1:.1f} km / {2:.1f} miles )".format(path, distance/1000, distance/1000/1.61))
        print("=============================================")
    else:
        print("Error message: " + paths_data["message"])
        print("*************************************************")
