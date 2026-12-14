"""
Locust load test for Matchmaking API
=====================================

Usage:
    # Install: pip install locust
    # Run UI:  locust -f locustfile.py
    # Run headless: locust -f locustfile.py --headless -u 50 -r 5 -t 60s --host http://localhost:8080

Endpoints tested:
- GET/POST/DELETE /api/cities
- GET/POST/DELETE /api/teams
- GET/POST /api/championships
- GET/POST /api/matches (generate)
- PUT /api/matches/{championshipId}/{matchId} (update score)
"""

import random
import uuid
from locust import HttpUser, task, between, events
from typing import List, Dict, Any


# Test data pools
BRAZILIAN_CITIES = [
    ("sp", "São Paulo", "SP", -23.5505, -46.6333),
    ("rj", "Rio de Janeiro", "RJ", -22.9068, -43.1729),
    ("bh", "Belo Horizonte", "MG", -19.9167, -43.9345),
    ("poa", "Porto Alegre", "RS", -30.0346, -51.2177),
    ("cur", "Curitiba", "PR", -25.4284, -49.2733),
    ("rec", "Recife", "PE", -8.0476, -34.8770),
    ("for", "Fortaleza", "CE", -3.7319, -38.5267),
    ("sal", "Salvador", "BA", -12.9714, -38.5014),
    ("goi", "Goiânia", "GO", -16.6869, -49.2648),
    ("bsb", "Brasília", "DF", -15.7975, -47.8826),
]

TEAM_NAMES = [
    "Flamengo", "Palmeiras", "São Paulo", "Santos", "Corinthians",
    "Grêmio", "Internacional", "Atlético Mineiro", "Cruzeiro", "Botafogo",
    "Fluminense", "Vasco", "Bahia", "Sport", "Fortaleza",
    "Ceará", "Athletico", "Coritiba", "Goiás", "Avaí",
]

SPORTS = ["futebol", "basquete", "volei", "handebol"]
FORMATS = ["league", "knockout", "group_knockout"]
ROUND_TYPES = ["single", "double"]


class MatchmakingUser(HttpUser):
    """Simulates a user managing championships and matches."""
    
    wait_time = between(1, 3)
    host = "http://localhost:8080"
    
    # Shared state across tasks
    created_cities: List[str] = []
    created_teams: List[str] = []
    created_championships: List[Dict[str, Any]] = []
    
    def on_start(self):
        """Setup: create some base data if needed."""
        self.ensure_base_data()
    
    def ensure_base_data(self):
        """Ensure we have cities and teams to work with."""
        # Create cities if empty
        if not self.created_cities:
            for city_id, name, state, lat, lng in BRAZILIAN_CITIES[:5]:
                resp = self.client.post("/api/cities", json={
                    "cityId": city_id,
                    "name": name,
                    "state": state,
                    "latitude": lat,
                    "longitude": lng
                })
                if resp.status_code in (200, 201):
                    self.created_cities.append(city_id)
        
        # Create teams if empty
        if not self.created_teams:
            for i, team_name in enumerate(TEAM_NAMES[:10]):
                city_id = self.created_cities[i % len(self.created_cities)]
                team_id = f"team_{team_name.lower().replace(' ', '_')}"
                resp = self.client.post("/api/teams", json={
                    "teamId": team_id,
                    "name": team_name,
                    "cityId": city_id,
                    "primaryColor": f"#{random.randint(0, 0xFFFFFF):06x}",
                    "secondaryColor": f"#{random.randint(0, 0xFFFFFF):06x}"
                })
                if resp.status_code in (200, 201):
                    self.created_teams.append(team_id)
    
    # ==================== READ OPERATIONS (high frequency) ====================
    
    @task(10)
    def list_cities(self):
        """GET /api/cities - List all cities."""
        self.client.get("/api/cities", name="/api/cities")
    
    @task(10)
    def list_teams(self):
        """GET /api/teams - List all teams."""
        self.client.get("/api/teams", name="/api/teams")
    
    @task(8)
    def list_championships(self):
        """GET /api/championships - List all championships."""
        self.client.get("/api/championships", name="/api/championships")
    
    @task(5)
    def list_matches(self):
        """GET /api/matches/{championshipId} - List matches for a championship."""
        if self.created_championships:
            champ = random.choice(self.created_championships)
            self.client.get(
                f"/api/matches/{champ['championshipId']}",
                name="/api/matches/[championshipId]"
            )
    
    # ==================== WRITE OPERATIONS (lower frequency) ====================
    
    @task(3)
    def create_city(self):
        """POST /api/cities - Create a new city."""
        city_id = f"city_{uuid.uuid4().hex[:8]}"
        name = f"Cidade {city_id}"
        state = random.choice(["SP", "RJ", "MG", "RS", "PR", "SC", "BA", "CE", "PE", "GO"])
        lat = round(random.uniform(-33.0, 5.0), 4)
        lng = round(random.uniform(-73.0, -34.0), 4)
        
        resp = self.client.post("/api/cities", json={
            "cityId": city_id,
            "name": name,
            "state": state,
            "latitude": lat,
            "longitude": lng
        }, name="/api/cities (POST)")
        
        if resp.status_code in (200, 201):
            self.created_cities.append(city_id)
    
    @task(3)
    def create_team(self):
        """POST /api/teams - Create a new team."""
        if not self.created_cities:
            return
            
        team_id = f"team_{uuid.uuid4().hex[:8]}"
        name = f"Time {team_id}"
        city_id = random.choice(self.created_cities)
        
        resp = self.client.post("/api/teams", json={
            "teamId": team_id,
            "name": name,
            "cityId": city_id,
            "primaryColor": f"#{random.randint(0, 0xFFFFFF):06x}",
            "secondaryColor": f"#{random.randint(0, 0xFFFFFF):06x}"
        }, name="/api/teams (POST)")
        
        if resp.status_code in (200, 201):
            self.created_teams.append(team_id)
    
    @task(2)
    def create_championship(self):
        """POST /api/championships - Create a new championship."""
        if len(self.created_teams) < 4:
            return
            
        championship_id = f"champ_{uuid.uuid4().hex[:8]}"
        team_ids = random.sample(self.created_teams, k=min(8, len(self.created_teams)))
        num_groups = random.randint(1, 3) if len(team_ids) >= 8 else None
        
        resp = self.client.post("/api/championships", json={
            "championshipId": championship_id,
            "name": f"Campeonato {championship_id}",
            "sport": random.choice(SPORTS),
            "format": random.choice(FORMATS),
            "status": "active",
            "teamIds": team_ids,
            "numberOfGroups": num_groups,
            "winnerId": None
        }, name="/api/championships (POST)")
        
        if resp.status_code in (200, 201):
            self.created_championships.append({
                "championshipId": championship_id,
                "teamIds": team_ids,
                "format": random.choice(FORMATS)
            })
    
    @task(2)
    def generate_matches(self):
        """POST /api/matches - Generate matches for a championship."""
        if not self.created_championships:
            return
            
        champ = random.choice(self.created_championships)
        format_type = champ.get("format", "league")
        
        # Select cities for matches
        match_cities = random.sample(self.created_cities, k=min(3, len(self.created_cities)))
        cities_dto = [{"cityId": c, "name": c, "state": "SP", "latitude": -23.5, "longitude": -46.6} 
                      for c in match_cities]
        
        # Determine round type based on format
        round_type = "double" if format_type == "league" else "single"
        
        resp = self.client.post("/api/matches", json={
            "championshipId": champ["championshipId"],
            "startDate": [2024, 3, 15],
            "intervalDays": 7,
            "cities": cities_dto,
            "roundType": round_type
        }, name="/api/matches (POST generate)")
        
        if resp.status_code in (200, 201):
            try:
                matches = resp.json()
                champ["matches"] = [m["matchId"] for m in matches]
                champ["lastGenerated"] = True
            except:
                pass
    
    @task(4)
    def update_match_score(self):
        """PUT /api/matches/{championshipId}/{matchId} - Update match score."""
        # Find a championship with generated matches
        champs_with_matches = [c for c in self.created_championships if c.get("matches")]
        if not champs_with_matches:
            return
            
        champ = random.choice(champs_with_matches)
        match_id = random.choice(champ["matches"])
        
        # Simulate realistic score update
        status_options = ["scheduled", "in_progress", "finished", "cancelled"]
        home_score = random.randint(0, 4) if random.random() > 0.3 else None
        away_score = random.randint(0, 4) if random.random() > 0.3 else None
        status = random.choice(status_options)
        
        # If finished, ensure scores are set
        if status == "finished":
            home_score = home_score or random.randint(0, 3)
            away_score = away_score or random.randint(0, 3)
        
        self.client.put(
            f"/api/matches/{champ['championshipId']}/{match_id}",
            json={
                "homeScore": home_score,
                "awayScore": away_score,
                "status": status
            },
            name="/api/matches/[championshipId]/[matchId] (PUT)"
        )
    
    # ==================== DELETE OPERATIONS (low frequency) ====================
    
    @task(1)
    def delete_city(self):
        """DELETE /api/cities/{cityId} - Delete a city."""
        if len(self.created_cities) <= 3:  # Keep minimum
            return
        city_id = self.created_cities.pop()
        self.client.delete(f"/api/cities/{city_id}", name="/api/cities/[cityId] (DELETE)")
    
    @task(1)
    def delete_team(self):
        """DELETE /api/teams/{teamId} - Delete a team."""
        if len(self.created_teams) <= 5:  # Keep minimum
            return
        team_id = self.created_teams.pop()
        self.client.delete(f"/api/teams/{team_id}", name="/api/teams/[teamId] (DELETE)")


class ReadOnlyUser(HttpUser):
    """Simulates read-only users (fans, viewers) - higher volume."""
    
    wait_time = between(0.5, 2)
    host = "http://localhost:8080"
    
    @task(20)
    def list_cities(self):
        self.client.get("/api/cities", name="/api/cities")
    
    @task(20)
    def list_teams(self):
        self.client.get("/api/teams", name="/api/teams")
    
    @task(15)
    def list_championships(self):
        self.client.get("/api/championships", name="/api/championships")
    
    @task(10)
    def list_matches(self):
        # Would need a known championship ID - skip for now
        pass


class ChampionshipManagerUser(HttpUser):
    """Simulates admins creating and managing full championships."""
    
    wait_time = between(2, 5)
    host = "http://localhost:8080"
    
    @task
    def full_championship_flow(self):
        """Complete flow: create cities -> teams -> championship -> generate matches -> update scores."""
        
        # 1. Create 4-6 cities
        city_ids = []
        for i in range(random.randint(4, 6)):
            city_id = f"flow_city_{uuid.uuid4().hex[:6]}"
            resp = self.client.post("/api/cities", json={
                "cityId": city_id,
                "name": f"Cidade {i+1}",
                "state": random.choice(["SP", "RJ", "MG", "RS"]),
                "latitude": round(random.uniform(-25, -20), 4),
                "longitude": round(random.uniform(-50, -44), 4)
            })
            if resp.status_code in (200, 201):
                city_ids.append(city_id)
        
        if len(city_ids) < 4:
            return
            
        # 2. Create 8-12 teams
        team_ids = []
        for i in range(random.randint(8, 12)):
            team_id = f"flow_team_{uuid.uuid4().hex[:6]}"
            resp = self.client.post("/api/teams", json={
                "teamId": team_id,
                "name": f"Time {i+1}",
                "cityId": random.choice(city_ids),
                "primaryColor": f"#{random.randint(0, 0xFFFFFF):06x}",
                "secondaryColor": f"#{random.randint(0, 0xFFFFFF):06x}"
            })
            if resp.status_code in (200, 201):
                team_ids.append(team_id)
        
        if len(team_ids) < 8:
            return
            
        # 3. Create championship
        championship_id = f"flow_champ_{uuid.uuid4().hex[:6]}"
        resp = self.client.post("/api/championships", json={
            "championshipId": championship_id,
            "name": f"Campeonato Flow {championship_id}",
            "sport": "futebol",
            "format": "league",
            "status": "active",
            "teamIds": team_ids,
            "numberOfGroups": 2,
            "winnerId": None
        })
        
        if resp.status_code not in (200, 201):
            return
            
        # 4. Generate matches
        cities_dto = [{"cityId": c, "name": c, "state": "SP", "latitude": -23.5, "longitude": -46.6} 
                      for c in city_ids[:3]]
        resp = self.client.post("/api/matches", json={
            "championshipId": championship_id,
            "startDate": [2024, 3, 15],
            "intervalDays": 7,
            "cities": cities_dto,
            "roundType": "double"
        })
        
        if resp.status_code not in (200, 201):
            return
            
        matches = resp.json()
        match_ids = [m["matchId"] for m in matches]
        
        # 5. Update scores for some matches (simulate match day)
        for match_id in random.sample(match_ids, k=min(5, len(match_ids))):
            self.client.put(
                f"/api/matches/{championship_id}/{match_id}",
                json={
                    "homeScore": random.randint(0, 3),
                    "awayScore": random.randint(0, 3),
                    "status": "finished"
                }
            )
        
        # 6. Cleanup - delete created resources
        for team_id in team_ids:
            self.client.delete(f"/api/teams/{team_id}")
        for city_id in city_ids:
            self.client.delete(f"/api/cities/{city_id}")


# ==================== EVENT HOOKS ====================

@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    print(f"🚀 Load test started - Target: {environment.host}")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    print(f"🛑 Load test stopped")


@events.request.add_listener
def on_request(request_type, name, response_time, response_length, exception, **kwargs):
    if exception:
        print(f"❌ {request_type} {name}: {exception}")


# ==================== SHAPE CLASS FOR LOAD PROFILES ====================

from locust import LoadTestShape

class StagesShape(LoadTestShape):
    """
    Load profile stages:
    - Warm up: 10 users for 30s
    - Ramp up: 50 users over 60s
    - Stress: 100 users for 60s
    - Spike: 200 users for 30s
    - Cool down: 10 users for 30s
    """
    
    stages = [
        {"duration": 30, "users": 10, "spawn_rate": 2},
        {"duration": 90, "users": 50, "spawn_rate": 5},
        {"duration": 150, "users": 100, "spawn_rate": 10},
        {"duration": 180, "users": 200, "spawn_rate": 20},
        {"duration": 210, "users": 10, "spawn_rate": 10},
    ]
    
    def tick(self):
        run_time = self.get_run_time()
        
        for stage in self.stages:
            if run_time < stage["duration"]:
                return (stage["users"], stage["spawn_rate"])
        
        return None


# Run with: locust -f locustfile.py --host http://localhost:8080
# Or headless: locust -f locustfile.py --headless -u 100 -r 10 -t 120s --host http://localhost:8080