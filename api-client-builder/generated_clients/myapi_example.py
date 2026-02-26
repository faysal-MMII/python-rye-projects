
# Myapi Usage Example

from myapi import Myapi

# Initialize client
client = Myapi()


# Get a single resource by ID
result = client.get_resource(resource_id=1)
print(result)


# List all resources
result = client.list_resources()
print(result)


# Create a new resource
result = client.create_resource(name="Example", value=42)
print(result)


# Clear cache
client.clear_cache()