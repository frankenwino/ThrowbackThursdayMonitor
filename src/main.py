import asyncio
import logging
import os
from browser_scraper import BrowserWebChecker
from pathlib import Path


def main():
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format='%(asctime)s %(levelname)s %(name)s: %(message)s',
    )

    url: str = "https://www.boras.se/upplevaochgora/kulturochnoje/borasbiorodakvarn/throwbackthursday.4.706b03641584ebf5394d6c1a.html"
    directory: Path = Path(__file__).resolve().parent
    db_file_path: Path = Path(directory, 'db.json')

    web_checker = BrowserWebChecker(url=url, db_file_path=db_file_path, headless=True)
    asyncio.run(web_checker.go())


if __name__ == "__main__":
    main()
