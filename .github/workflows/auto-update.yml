name: Auto Update Permits

on:
  schedule:
    - cron: '0 */6 * * *'
  workflow_dispatch:

permissions:
  contents: write

jobs:
  update:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install requests
        run: pip install requests

      - name: Fetch latest permits
        run: python update_permits.py

      - name: Save updated permits.json
        run: |
          git config user.name "PermitBot"
          git config user.email "actions@github.com"
          git add permits.json
          git diff --staged --quiet || git commit -m "chore: update permits $(date -u +'%Y-%m-%d %H:%M UTC')"
          git push
