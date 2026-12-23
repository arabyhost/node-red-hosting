// One domain in a line, without www: example.com
const names = Array.from(new Set(String(msg.payload).toLowerCase().split(/[\s,;]+/)
    .map(name => name.replace(/^https?:\/\//, '').replace(/^www\./, '').replace(/\/.*$/, '')).filter(name => name.includes('.'))));

names.forEach((name, index) => node.send({
    domain: name,
    url: 'https://rdap.org/domain/' + encodeURIComponent(name),
    headers: { Accept: 'application/rdap+json' },
    parts: { id: msg._msgid, index: index, count: names.length, type: 'array' }
}));
return null;
