
import requests
import json
from typing import Optional, Dict, Any

class Myapi:
    """Auto-generated API client for https://api.example.com"""
    
    def __init__(self, base_url: str = "https://api.example.com", timeout: int = 10):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()
        self._cache = {}
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Internal request handler with error handling and caching"""
        url = f"{self.base_url}{endpoint}"
        cache_key = f"{method}:{url}"
        
        # Check cache for GET requests
        if method.upper() == "GET" and cache_key in self._cache:
            print(f"✓ Cache hit: {endpoint}")
            return self._cache[cache_key]
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                timeout=self.timeout,
                **kwargs
            )
            response.raise_for_status()
            data = response.json()
            
            # Cache successful GET requests
            if method.upper() == "GET":
                self._cache[cache_key] = data
            
            return data
            
        except requests.exceptions.HTTPError as e:
            print(f"HTTP Error: {e}")
            return {"error": str(e), "status_code": response.status_code}
        except requests.exceptions.Timeout:
            print(f"Request timed out after {self.timeout}s")
            return {"error": "Request timeout"}
        except requests.exceptions.RequestException as e:
            print(f"Request failed: {e}")
            return {"error": str(e)}
        except json.JSONDecodeError:
            print("Failed to decode JSON response")
            return {"error": "Invalid JSON response", "text": response.text}
    
    def clear_cache(self):
        """Clear the response cache"""
        self._cache.clear()
        print("✓ Cache cleared")


    def get_resource(self, resource_id):
        """Get a single resource by ID"""
        
        endpoint = "/resource/{id}".format(id=resource_id)
        
        
        return self._request("GET", endpoint)
        

    def list_resources(self):
        """List all resources"""
        
        endpoint = "/resources"
        
        
        return self._request("GET", endpoint)
        

    def create_resource(self, name, value):
        """Create a new resource"""
        
        endpoint = "/resources"
        
        
        data = { "name": name, "value": value }
        return self._request("POST", endpoint, json=data)
        
