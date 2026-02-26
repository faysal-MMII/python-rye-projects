import click
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import json
import csv
import time
from pathlib import Path

@click.group()
def cli():
    """Web Scraper CLI - Extract data from websites"""
    pass

@cli.command()
@click.argument('url')
@click.option('--output', '-o', default='links.json', help='Output file (json or csv)')
@click.option('--limit', '-l', type=int, help='Limit number of links')
@click.option('--delay', '-d', type=float, default=1.0, help='Delay between requests (seconds)')
def links(url, output, limit, delay):
    """Extract all links from a webpage"""
    click.echo(f"🔍 Scraping links from: {url}")
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        click.echo(f"❌ Error fetching URL: {e}", err=True)
        return
    
    soup = BeautifulSoup(response.content, 'html.parser')
    
    all_links = []
    for link in soup.find_all('a', href=True):
        href = link['href']
        full_url = urljoin(url, href)
        text = link.get_text(strip=True) or 'No text'
        
        all_links.append({
            'url': full_url,
            'text': text,
            'domain': urlparse(full_url).netloc
        })
        
        if limit and len(all_links) >= limit:
            break
    
    click.echo(f"✅ Found {len(all_links)} links")
    
    # Save to file
    output_path = Path(output)
    
    if output_path.suffix == '.json':
        with open(output_path, 'w') as f:
            json.dump(all_links, f, indent=2)
    elif output_path.suffix == '.csv':
        with open(output_path, 'w', newline='') as f:
            if all_links:
                writer = csv.DictWriter(f, fieldnames=all_links[0].keys())
                writer.writeheader()
                writer.writerows(all_links)
    else:
        click.echo("⚠️  Unsupported format. Use .json or .csv", err=True)
        return
    
    click.echo(f"💾 Saved to: {output_path}")

@cli.command()
@click.argument('url')
@click.option('--tag', '-t', default='p', help='HTML tag to extract')
@click.option('--class-name', '-c', help='CSS class filter')
@click.option('--output', '-o', default='content.txt', help='Output file')
def text(url, tag, class_name, output):
    """Extract text content from specific HTML tags"""
    click.echo(f"🔍 Extracting <{tag}> tags from: {url}")
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        click.echo(f"❌ Error fetching URL: {e}", err=True)
        return
    
    soup = BeautifulSoup(response.content, 'html.parser')
    
    if class_name:
        elements = soup.find_all(tag, class_=class_name)
    else:
        elements = soup.find_all(tag)
    
    texts = [elem.get_text(strip=True) for elem in elements]
    
    click.echo(f"✅ Found {len(texts)} <{tag}> elements")
    
    with open(output, 'w') as f:
        for i, text in enumerate(texts, 1):
            f.write(f"{i}. {text}\n\n")
    
    click.echo(f"💾 Saved to: {output}")
    
    # Preview first 3
    if texts:
        click.echo("\n📄 Preview:")
        for i, text in enumerate(texts[:3], 1):
            preview = text[:100] + "..." if len(text) > 100 else text
            click.echo(f"  {i}. {preview}")

@cli.command()
@click.argument('url')
@click.option('--output', '-o', default='images.json', help='Output file')
@click.option('--min-width', type=int, help='Minimum image width')
def images(url, output, min_width):
    """Extract all image URLs from a webpage"""
    click.echo(f"🔍 Scraping images from: {url}")
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        click.echo(f"❌ Error fetching URL: {e}", err=True)
        return
    
    soup = BeautifulSoup(response.content, 'html.parser')
    
    all_images = []
    for img in soup.find_all('img'):
        src = img.get('src') or img.get('data-src')
        if not src:
            continue
        
        full_url = urljoin(url, src)
        alt = img.get('alt', 'No alt text')
        width = img.get('width')
        
        if min_width and width:
            try:
                if int(width) < min_width:
                    continue
            except ValueError:
                pass
        
        all_images.append({
            'url': full_url,
            'alt': alt,
            'width': width or 'unknown'
        })
    
    click.echo(f"✅ Found {len(all_images)} images")
    
    with open(output, 'w') as f:
        json.dump(all_images, f, indent=2)
    
    click.echo(f"💾 Saved to: {output}")

@cli.command()
@click.argument('url')
def info(url):
    """Get basic information about a webpage"""
    click.echo(f"🔍 Analyzing: {url}")
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        click.echo(f"❌ Error fetching URL: {e}", err=True)
        return
    
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Extract metadata
    title = soup.find('title')
    title_text = title.get_text(strip=True) if title else 'No title'
    
    meta_desc = soup.find('meta', attrs={'name': 'description'})
    description = meta_desc.get('content', 'No description') if meta_desc else 'No description'
    
    # Count elements
    links = len(soup.find_all('a'))
    images = len(soup.find_all('img'))
    headings = len(soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']))
    
    click.echo("\n" + "="*60)
    click.echo(f"📄 Title: {title_text}")
    click.echo(f"📝 Description: {description[:100]}...")
    click.echo(f"🔗 Links: {links}")
    click.echo(f"🖼️  Images: {images}")
    click.echo(f"📑 Headings: {headings}")
    click.echo(f"📊 Content Length: {len(response.content)} bytes")
    click.echo(f"⏱️  Response Time: {response.elapsed.total_seconds():.2f}s")
    click.echo("="*60 + "\n")

@cli.command()
@click.argument('urls', nargs=-1, required=True)
@click.option('--output', '-o', default='batch_results.json', help='Output file')
@click.option('--delay', '-d', type=float, default=2.0, help='Delay between requests')
def batch(urls, output, delay):
    """Scrape multiple URLs (provide URLs separated by space)"""
    click.echo(f"🔍 Batch scraping {len(urls)} URLs...")
    
    results = []
    
    with click.progressbar(urls, label='Scraping') as bar:
        for url in bar:
            try:
                response = requests.get(url, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                title = soup.find('title')
                
                results.append({
                    'url': url,
                    'status': 'success',
                    'title': title.get_text(strip=True) if title else 'No title',
                    'links': len(soup.find_all('a')),
                    'images': len(soup.find_all('img'))
                })
            except requests.exceptions.RequestException as e:
                results.append({
                    'url': url,
                    'status': 'error',
                    'error': str(e)
                })
            
            time.sleep(delay)
    
    with open(output, 'w') as f:
        json.dump(results, f, indent=2)
    
    click.echo(f"\n✅ Scraped {len(results)} URLs")
    click.echo(f"💾 Saved to: {output}")

if __name__ == '__main__':
    cli()