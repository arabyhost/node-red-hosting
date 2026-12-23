# Node-RED flows for hosting and domains

[![Tests](https://github.com/arabyhost/node-red-hosting/actions/workflows/tests.yml/badge.svg)](https://github.com/arabyhost/node-red-hosting/actions/workflows/tests.yml)

Two flows made only of the nodes [Node-RED](https://nodered.org/) already has. Nothing to install: copy a file, then *Menu → Import* and paste. Both work with any hosting company and any registrar. Every change is tested on a running Node-RED 4.1 and 5.0.

## 1. Watch a cPanel hosting account

[`flows/cpanel-account-watch.json`](flows/cpanel-account-watch.json) asks cPanel every hour about disk space, number of files, the month's bandwidth, every mailbox and the certificate of every domain. It speaks only when something changes, such as `Disk space is at 95%` or `The certificate of example.com ends in 4 days`.

Create a token in cPanel under *Security → Manage API Tokens*, then double-click the flow's tab and fill:

| | |
|---|---|
| `CPANEL_HOST` | The name in the address of your cPanel, such as `server.example.com` |
| `CPANEL_USER` | The cPanel username |
| `CPANEL_TOKEN` | The token. It opens the whole account, so give it an expiry date. Node-RED keeps it as a credential, so it is not in the flow when you export it |
| `WARN_PERCENT`, `SSL_DAYS` | `80` and `10` |

The flow only reads. It needs no root and no WHM. [What each number means, and what to do when it is too high](https://arabyhost.com/en/guides/monitor-cpanel-account/).

## 2. When do my domains end?

[`flows/domain-expiry-watch.json`](flows/domain-expiry-watch.json) asks the registries every morning, through [RDAP](https://about.rdap.org/), when each of your domains ends. It names the ones that end within 30 days, the ones that ended, and the ones the registry put on hold.

Write your domains in the first node, one in a line. It works with extensions that publish RDAP, such as `.com`, `.net`, `.org` and most new ones. Many country extensions do not, and the flow says so.

## Send the result somewhere

Both flows end at a debug node. Connect the same point to your mail, chat or phone alert: `msg.title` and `msg.payload` are ready to send.

## Change a flow

The programs inside the nodes are in `src`. `python3 build.py` puts them in `flows`, and `python3 tests/run.py` tests them on the Node-RED at `http://127.0.0.1:1880`. It replaces the flows there, so use an empty one.

MIT licence, by [ArabyHost](https://arabyhost.com/en/). Questions: support@arabyhost.com
