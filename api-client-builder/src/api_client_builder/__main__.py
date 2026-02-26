import click
import requests
import json
from pathlib import Path
from jinja2 import Template
import time

OUTPUT_DIR = Path("generated_clients")
CACHE_DIR = Path("cache")

CLIENT_TEMPLATE = """
import requests
import json
from typing import Optional, Dict, Any

class {{ class_name }}:
    \"\"\"Auto-generated API client for {{ base_url }}\"\"\"
    
    def __init__(self, base_url: str = "{{ base_url }}", timeout: int = 10):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()
        self._cache = {}
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        \"\"\"Internal request handler with error handling and caching\"\"\"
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
        \"\"\"Clear the response cache\"\"\"
        self._cache.clear()
        print("✓ Cache cleared")

{% for endpoint in endpoints %}
    def {{ endpoint.method_name }}(self{% if endpoint.params %}, {{ endpoint.params }}{% endif %}):
        \"\"\"{{ endpoint.description }}\"\"\"
        {% if endpoint.path_params %}
        endpoint = "{{ endpoint.path }}".format({{ endpoint.path_params }})
        {% else %}
        endpoint = "{{ endpoint.path }}"
        {% endif %}
        {% if endpoint.query_params %}
        params = { {{ endpoint.query_params }} }
        return self._request("{{ endpoint.http_method }}", endpoint, params=params)
        {% elif endpoint.body_params %}
        data = { {{ endpoint.body_params }} }
        return self._request("{{ endpoint.http_method }}", endpoint, json=data)
        {% else %}
        return self._request("{{ endpoint.http_method }}", endpoint)
        {% endif %}
{% endfor %}
"""

USAGE_TEMPLATE = """
# {{ class_name }} Usage Example

from {{ module_name }} import {{ class_name }}

# Initialize client
client = {{ class_name }}()

{% for endpoint in endpoints %}
# {{ endpoint.description }}
result = client.{{ endpoint.method_name }}({% if endpoint.example_params %}{{ endpoint.example_params }}{% endif %})
print(result)

{% endfor %}
# Clear cache
client.clear_cache()
"""

def ensure_dirs():
    """Create output and cache directories"""
    OUTPUT_DIR.mkdir(exist_ok=True)
    CACHE_DIR.mkdir(exist_ok=True)

@click.group()
def cli():
    """API Client Builder - Generate Python clients from API definitions"""
    ensure_dirs()

@cli.command()
@click.option('--name', prompt='Client name', help='Name for the API client')
@click.option('--base-url', prompt='Base URL', help='Base URL of the API')
def create(name, base_url):
    """Create a new API client template"""
    class_name = ''.join(word.capitalize() for word in name.split('_'))
    module_name = name.lower().replace(' ', '_')
    
    # Default endpoints
    endpoints = [
        {
            'method_name': 'get_resource',
            'description': 'Get a single resource by ID',
            'http_method': 'GET',
            'path': '/resource/{id}',
            'params': 'resource_id',
            'path_params': 'id=resource_id',
            'query_params': '',
            'body_params': '',
            'example_params': 'resource_id=1'
        },
        {
            'method_name': 'list_resources',
            'description': 'List all resources',
            'http_method': 'GET',
            'path': '/resources',
            'params': '',
            'path_params': '',
            'query_params': '',
            'body_params': '',
            'example_params': ''
        },
        {
            'method_name': 'create_resource',
            'description': 'Create a new resource',
            'http_method': 'POST',
            'path': '/resources',
            'params': 'name, value',
            'path_params': '',
            'query_params': '',
            'body_params': '"name": name, "value": value',
            'example_params': 'name="Example", value=42'
        }
    ]
    
    # Generate client code
    template = Template(CLIENT_TEMPLATE)
    client_code = template.render(
        class_name=class_name,
        base_url=base_url,
        endpoints=endpoints
    )
    
    # Save client file
    client_file = OUTPUT_DIR / f"{module_name}.py"
    with open(client_file, 'w') as f:
        f.write(client_code)
    
    click.echo(f"✅ Generated client: {client_file}")
    
    # Generate usage example
    usage_template = Template(USAGE_TEMPLATE)
    usage_code = usage_template.render(
        class_name=class_name,
        module_name=module_name,
        endpoints=endpoints
    )
    
    usage_file = OUTPUT_DIR / f"{module_name}_example.py"
    with open(usage_file, 'w') as f:
        f.write(usage_code)
    
    click.echo(f"📄 Generated example: {usage_file}")
    click.echo(f"\n🚀 To use: python {client_file}")

@cli.command()
@click.argument('client_file', type=click.Path(exists=True))
@click.option('--method', prompt='Method name', help='Method to call')
@click.option('--args', default='', help='Arguments as JSON')
def test(client_file, method, args):
    """Test an API client method"""
    click.echo(f"🧪 Testing {client_file} -> {method}()")
    
    # This is a simplified test - in production you'd dynamically import
    click.echo("⚠️  Manual testing recommended. Check the generated example file.")

@cli.command()
def list_clients():
    """List all generated API clients"""
    clients = list(OUTPUT_DIR.glob("*.py"))
    clients = [c for c in clients if not c.name.endswith('_example.py')]
    
    if not clients:
        click.echo("📁 No clients generated yet")
        return
    
    click.echo(f"\n🔧 Generated API Clients ({len(clients)}):")
    click.echo("=" * 60)
    
    for client in clients:
        size = client.stat().st_size / 1024
        click.echo(f"  • {client.name} ({size:.2f} KB)")
    
    click.echo()

@cli.command()
@click.argument('url')
@click.option('--name', prompt='Client name', help='Name for the client')
def from_api(url, name):
    """Generate client by fetching API endpoints (e.g., JSONPlaceholder)"""
    click.echo(f"🔍 Analyzing API at: {url}")
    
    try:
        # Try to fetch the API root
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        # For demo purposes, we'll create a client for JSONPlaceholder-like APIs
        class_name = ''.join(word.capitalize() for word in name.split('_'))
        module_name = name.lower().replace(' ', '_')
        
        endpoints = [
            {
                'method_name': 'get_posts',
                'description': 'Get all posts',
                'http_method': 'GET',
                'path': '/posts',
                'params': '',
                'path_params': '',
                'query_params': '',
                'body_params': '',
                'example_params': ''
            },
            {
                'method_name': 'get_post',
                'description': 'Get a single post',
                'http_method': 'GET',
                'path': '/posts/{id}',
                'params': 'post_id',
                'path_params': 'id=post_id',
                'query_params': '',
                'body_params': '',
                'example_params': 'post_id=1'
            },
            {
                'method_name': 'create_post',
                'description': 'Create a new post',
                'http_method': 'POST',
                'path': '/posts',
                'params': 'title, body, user_id',
                'path_params': '',
                'query_params': '',
                'body_params': '"title": title, "body": body, "userId": user_id',
                'example_params': 'title="Hello", body="World", user_id=1'
            },
            {
                'method_name': 'get_users',
                'description': 'Get all users',
                'http_method': 'GET',
                'path': '/users',
                'params': '',
                'path_params': '',
                'query_params': '',
                'body_params': '',
                'example_params': ''
            }
        ]
        
        template = Template(CLIENT_TEMPLATE)
        client_code = template.render(
            class_name=class_name,
            base_url=url,
            endpoints=endpoints
        )
        
        client_file = OUTPUT_DIR / f"{module_name}.py"
        with open(client_file, 'w') as f:
            f.write(client_code)
        
        click.echo(f"✅ Generated client: {client_file}")
        
        # Generate example
        usage_template = Template(USAGE_TEMPLATE)
        usage_code = usage_template.render(
            class_name=class_name,
            module_name=module_name,
            endpoints=endpoints
        )
        
        usage_file = OUTPUT_DIR / f"{module_name}_example.py"
        with open(usage_file, 'w') as f:
            f.write(usage_code)
        
        click.echo(f"📄 Generated example: {usage_file}")
        
    except requests.exceptions.RequestException as e:
        click.echo(f"❌ Failed to fetch API: {e}", err=True)

if __name__ == '__main__':
    cli()