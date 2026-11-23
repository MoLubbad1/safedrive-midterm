import argparse
from datetime import datetime
from pathlib import Path
from time import sleep

import requests


def send_image(img, url):
    now = datetime.now()
    data = {'date': now.strftime('%m/%d/%Y'), 'time': now.strftime('%H:%M:%S')}
    with open(img, 'rb') as image_file:
        response = requests.post(url, files={'image': image_file},
                                 data=data, timeout=10)
    response.raise_for_status()
    print(f'Successfully sent {img.name}')


def main():
    parser = argparse.ArgumentParser(description='Send SafeDrive demo images.')
    parser.add_argument('--url', default='http://localhost:8000/classify-image')
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent / 'driver_images'
    for i in range(8):
        send_image(folder / f'driver_image({i}).png', args.url)
        if i < 7:
            sleep(5)


if __name__ == '__main__':
    main()
