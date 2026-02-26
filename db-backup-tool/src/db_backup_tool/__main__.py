import click
import subprocess
import gzip
import shutil
from pathlib import Path
from datetime import datetime
import json
import schedule
import time
import os

BACKUP_DIR = Path("backups")
CONFIG_FILE = Path("backup_config.json")

def ensure_backup_dir():
    """Create backup directory if it doesn't exist"""
    BACKUP_DIR.mkdir(exist_ok=True)

def load_config():
    """Load backup configuration"""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}

def save_config(config):
    """Save backup configuration"""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)

def generate_backup_filename(db_name, compress=True):
    """Generate timestamped backup filename"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{db_name}_{timestamp}.sql"
    if compress:
        filename += ".gz"
    return BACKUP_DIR / filename

def compress_file(source_path):
    """Compress a file using gzip"""
    compressed_path = Path(str(source_path) + ".gz")
    
    with open(source_path, 'rb') as f_in:
        with gzip.open(compressed_path, 'wb') as f_out:
            shutil.copyfileobj(f_in, f_out)
    
    source_path.unlink()  # Remove uncompressed file
    return compressed_path

def rotate_backups(db_name, keep=5):
    """Keep only the N most recent backups"""
    backups = sorted(BACKUP_DIR.glob(f"{db_name}_*.sql*"), reverse=True)
    
    for old_backup in backups[keep:]:
        click.echo(f"🗑️  Deleting old backup: {old_backup.name}")
        old_backup.unlink()

@click.group()
def cli():
    """Database Backup Tool - Automate your database backups"""
    ensure_backup_dir()

@cli.command()
@click.option('--db-name', prompt='Database name', help='Name of the SQLite database')
@click.option('--compress/--no-compress', default=True, help='Compress backup with gzip')
@click.option('--rotate', type=int, default=5, help='Number of backups to keep')
def backup_sqlite(db_name, compress, rotate):
    """Backup a SQLite database"""
    db_path = Path(f"{db_name}.db")
    
    if not db_path.exists():
        click.echo(f"❌ Database not found: {db_path}", err=True)
        return
    
    click.echo(f"🔄 Backing up SQLite database: {db_name}")
    
    # Create SQL dump
    sql_file = generate_backup_filename(db_name, compress=False)
    
    try:
        # Use sqlite3 command to create dump
        with open(sql_file, 'w') as f:
            subprocess.run(
                ['sqlite3', str(db_path), '.dump'],
                stdout=f,
                check=True
            )
        
        click.echo(f"✅ Dump created: {sql_file.name}")
        
        # Compress if requested
        if compress:
            compressed = compress_file(sql_file)
            click.echo(f"🗜️  Compressed: {compressed.name}")
            final_file = compressed
        else:
            final_file = sql_file
        
        # Rotate old backups
        if rotate > 0:
            rotate_backups(db_name, rotate)
        
        click.echo(f"💾 Backup complete: {final_file}")
        
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ Backup failed: {e}", err=True)
        if sql_file.exists():
            sql_file.unlink()

@cli.command()
@click.option('--db-name', prompt='Database name', help='PostgreSQL database name')
@click.option('--user', prompt='Username', help='Database username')
@click.option('--host', default='localhost', help='Database host')
@click.option('--compress/--no-compress', default=True, help='Compress backup')
@click.option('--rotate', type=int, default=5, help='Backups to keep')
def backup_postgres(db_name, user, host, compress, rotate):
    """Backup a PostgreSQL database"""
    click.echo(f"🔄 Backing up PostgreSQL database: {db_name}")
    
    sql_file = generate_backup_filename(db_name, compress=False)
    
    try:
        # Use pg_dump to create backup
        with open(sql_file, 'w') as f:
            subprocess.run(
                ['pg_dump', '-h', host, '-U', user, db_name],
                stdout=f,
                check=True
            )
        
        click.echo(f"✅ Dump created: {sql_file.name}")
        
        if compress:
            compressed = compress_file(sql_file)
            click.echo(f"🗜️  Compressed: {compressed.name}")
            final_file = compressed
        else:
            final_file = sql_file
        
        if rotate > 0:
            rotate_backups(db_name, rotate)
        
        click.echo(f"💾 Backup complete: {final_file}")
        
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ Backup failed: {e}", err=True)
        if sql_file.exists():
            sql_file.unlink()

@cli.command()
@click.option('--db-name', prompt='Database name', help='MySQL database name')
@click.option('--user', prompt='Username', help='Database username')
@click.option('--password', prompt=True, hide_input=True, help='Database password')
@click.option('--host', default='localhost', help='Database host')
@click.option('--compress/--no-compress', default=True, help='Compress backup')
@click.option('--rotate', type=int, default=5, help='Backups to keep')
def backup_mysql(db_name, user, password, host, compress, rotate):
    """Backup a MySQL database"""
    click.echo(f"🔄 Backing up MySQL database: {db_name}")
    
    sql_file = generate_backup_filename(db_name, compress=False)
    
    try:
        # Use mysqldump to create backup
        with open(sql_file, 'w') as f:
            subprocess.run(
                ['mysqldump', '-h', host, '-u', user, f'-p{password}', db_name],
                stdout=f,
                check=True
            )
        
        click.echo(f"✅ Dump created: {sql_file.name}")
        
        if compress:
            compressed = compress_file(sql_file)
            click.echo(f"🗜️  Compressed: {compressed.name}")
            final_file = compressed
        else:
            final_file = sql_file
        
        if rotate > 0:
            rotate_backups(db_name, rotate)
        
        click.echo(f"💾 Backup complete: {final_file}")
        
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ Backup failed: {e}", err=True)
        if sql_file.exists():
            sql_file.unlink()

@cli.command()
@click.argument('backup_file', type=click.Path(exists=True))
@click.option('--db-name', prompt='Database name', help='Target SQLite database')
def restore_sqlite(backup_file, db_name):
    """Restore a SQLite database from backup"""
    backup_path = Path(backup_file)
    db_path = Path(f"{db_name}.db")
    
    click.echo(f"⚠️  This will overwrite {db_path}")
    if not click.confirm('Continue?'):
        return
    
    click.echo(f"🔄 Restoring from: {backup_path.name}")
    
    try:
        # Decompress if needed
        if backup_path.suffix == '.gz':
            click.echo("📦 Decompressing backup...")
            temp_sql = BACKUP_DIR / "temp_restore.sql"
            
            with gzip.open(backup_path, 'rb') as f_in:
                with open(temp_sql, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            sql_file = temp_sql
        else:
            sql_file = backup_path
        
        # Restore database
        with open(sql_file, 'r') as f:
            subprocess.run(
                ['sqlite3', str(db_path)],
                stdin=f,
                check=True
            )
        
        # Clean up temp file
        if backup_path.suffix == '.gz':
            temp_sql.unlink()
        
        click.echo(f"✅ Database restored: {db_path}")
        
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ Restore failed: {e}", err=True)

@cli.command()
def list_backups():
    """List all available backups"""
    backups = sorted(BACKUP_DIR.glob("*.sql*"), reverse=True)
    
    if not backups:
        click.echo("📁 No backups found")
        return
    
    click.echo(f"\n📦 Available Backups ({len(backups)}):")
    click.echo("=" * 70)
    
    for backup in backups:
        size = backup.stat().st_size / 1024  # KB
        modified = datetime.fromtimestamp(backup.stat().st_mtime)
        
        click.echo(f"  {backup.name}")
        click.echo(f"    Size: {size:.2f} KB | Modified: {modified.strftime('%Y-%m-%d %H:%M:%S')}")
        click.echo()

@cli.command()
@click.option('--db-name', prompt='Database name', help='Database to schedule')
@click.option('--db-type', type=click.Choice(['sqlite', 'postgres', 'mysql']), prompt='Database type')
@click.option('--interval', type=int, prompt='Backup interval (hours)', help='Hours between backups')
def schedule_backup(db_name, db_type, interval):
    """Schedule automatic backups (runs in foreground)"""
    click.echo(f"⏰ Scheduling {db_type} backup for '{db_name}' every {interval} hour(s)")
    click.echo("Press Ctrl+C to stop\n")
    
    def backup_job():
        click.echo(f"\n🔄 Running scheduled backup at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if db_type == 'sqlite':
            ctx = click.Context(backup_sqlite)
            ctx.invoke(backup_sqlite, db_name=db_name, compress=True, rotate=5)
        
        click.echo("✅ Scheduled backup complete\n")
    
    # Run immediately
    backup_job()
    
    # Schedule recurring backups
    schedule.every(interval).hours.do(backup_job)
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)
    except KeyboardInterrupt:
        click.echo("\n\n👋 Scheduler stopped")

if __name__ == '__main__':
    cli()