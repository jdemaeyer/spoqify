import logging
import os
import re

import aiohttp
import quart
from quart_cors import cors

from spoqify.utils import RecentCounter


if os.getenv('SENTRY_DSN'):
    import sentry_sdk
    from sentry_sdk.integrations.quart import QuartIntegration
    sentry_sdk.init(
       dsn=os.getenv('SENTRY_DSN'),
       traces_sample_rate=1.,
       integrations=[QuartIntegration()]
    )


app = quart.Quart('spoqify')
app = cors(app)

app.config['AUTH_FILE_PATH'] = 'data/auth'
app.config['USER_AGENT'] = (
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 '
    '(KHTML, like Gecko) Version/17.10 Safari/605.1.1')
app.config['QUART_CORS_ALLOW_ORIGIN'] = [
    'https://spoqify.com',
    re.compile(r'https?:\/\/(.*\.)?spotify\.com'),
]
app.config['QUART_CORS_EXPOSE_HEADERS'] = ['*']
app.config['SPOTIFY_CLIENT_ID'] = os.getenv('SPOTIFY_CLIENT_ID')
app.config['SPOTIFY_CLIENT_SECRET'] = os.getenv('SPOTIFY_CLIENT_SECRET')


@app.before_serving
async def startup():
    app.logger.setLevel(logging.DEBUG)
    # Disable some third-party noise
    logging.getLogger('asyncio').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    app.session = aiohttp.ClientSession(
        raise_for_status=True,
        # Spotify cuts off zstd response bodies at 65535 bytes
        headers={'Accept-Encoding': 'gzip, deflate, br'},
    )
    app.tasks = {}
    app.recent_reqs = RecentCounter()
    app.rejected_urls = {}


@app.after_serving
async def shutdown():
    await app.session.close()


import spoqify.cli  # noqa
import spoqify.routes  # noqa
