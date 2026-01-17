# Readwise to reMarkable

![readwise-to-remarkable](image.png)

Bidirectional sync between Readwise Reader and your reMarkable tablet:
- **Readwise → reMarkable**: Sync documents tagged with "remarkable" to your tablet
- **reMarkable → Readwise**: Upload highlights from your reMarkable back to Readwise

> [!NOTE]
> Uploading an EPUB file directly to reMarkable is better than using this script, as it preserves the original formatting and layout.

## Features

- Sync articles and PDFs from Readwise Reader to reMarkable
- Upload highlights from reMarkable (via remarking) to Readwise
- Dry-run mode to preview changes without syncing
- Automatic HTML to EPUB conversion with embedded images
- Track exported documents to prevent duplicates
- Configuration validation with helpful error messages
- Full logging support with verbose mode

## Installation

### Prerequisites

1. [rmapi](https://github.com/ddvk/rmapi) - to upload files to your reMarkable
2. [Readwise access token](https://readwise.io/access_token) - to authenticate with Readwise API
3. (Optional) [remarking](https://github.com/lucasrla/remarking) - to export highlights from reMarkable

### Setup

1. Clone this repository:
```bash
git clone https://github.com/donmerendolo/readwise-to-remarkable
cd readwise-to-remarkable
```

2. Install requirements:
```bash
pip install -r requirements.txt
```
(recommended to use a virtual environment)

3. Edit `config.cfg` with your settings:
```ini
[readwise]
access_token = your_readwise_access_token_here

[remarkable]
rmapi_path = rmapi
folder = Readwise

[sync]
locations = new,later,shortlist
tag = remarkable
```

## Usage

### Sync Documents (Readwise → reMarkable)

1. Add tag `remarkable` to documents in Readwise Reader that you want to sync.
2. Run the sync:
```bash
python sync.py sync
```

Or simply:
```bash
python sync.py
```

### Preview Sync (Dry Run)

See what would be synced without making changes:
```bash
python sync.py sync --dry-run
```

### Upload Highlights (reMarkable → Readwise)

First, export highlights from your reMarkable using [remarking](https://github.com/lucasrla/remarking):
```bash
remarking export highlights.json
```

Then upload to Readwise:
```bash
python sync.py highlights highlights.json
```

Preview what would be uploaded:
```bash
python sync.py highlights highlights.json --dry-run
```

### Verbose Logging

Add `-v` for detailed logging:
```bash
python sync.py -v sync
python sync.py -v highlights highlights.json
```

## CLI Reference

```
usage: sync.py [-h] [-v] {sync,highlights} ...

Bidirectional sync between Readwise and reMarkable

positional arguments:
  {sync,highlights}  Available commands
    sync             Sync documents from Readwise Reader to reMarkable
    highlights       Upload highlights from reMarkable to Readwise

options:
  -h, --help         show this help message and exit
  -v, --verbose      Enable verbose logging

Examples:
  sync.py sync                    Sync documents from Readwise to reMarkable
  sync.py sync --dry-run          Preview sync without making changes
  sync.py highlights hl.json      Upload highlights to Readwise
  sync.py highlights hl.json -n   Preview highlight upload
```

## Configuration Options

### Readwise Settings
- `access_token`: Your Readwise access token (required)

### reMarkable Settings
- `rmapi_path`: Path to rmapi executable (default: `rmapi`)
- `folder`: Folder name on reMarkable where documents will be uploaded (default: `Readwise`)

### Sync Settings
- `locations`: Comma-separated list of Readwise locations to sync from
  - Options: `new`, `later`, `shortlist`, `archive`, `feed`
  - Default: `new,later,shortlist`
- `tag`: Tag name to filter documents by (default: `remarkable`)

## Development

### Running Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

### Project Structure

```
readwise-to-remarkable/
├── sync.py           # Main CLI and orchestrator
├── readwise_api.py   # Readwise Reader API client
├── converter.py      # HTML to EPUB converter
├── uploader.py       # reMarkable upload via rmapi
├── tracker.py        # Export tracking
├── highlights.py     # Highlight upload to Readwise
├── config.py         # Configuration management
└── tests/            # Test suite
```

## License

AGPL-3.0 - see [LICENSE.md](LICENSE.md)
