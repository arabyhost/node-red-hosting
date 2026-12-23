const warn = Number(env.get('WARN_PERCENT')) || 80, days = Number(env.get('SSL_DAYS')) || 10;
const account = msg.payload, problems = [], figures = {};
const refused = Object.keys(account).filter(name => account[name].error);

function share(name, used, limit) {
    used = Number(used); limit = Number(limit);
    if (!(limit > 0)) return;                       // no limit, so no share
    const percent = Math.round(used / limit * 100);
    figures[name] = percent + '%';
    if (percent >= warn) problems.push(name + ' is at ' + percent + '%');
}
function data(name) { return account[name].data || []; }

for (const item of data('usage')) {
    if (item.id === 'disk_usage') share('Disk space', item.usage, item.maximum);
    if (item.id === 'bandwidth') share('Bandwidth of the month', item.usage, item.maximum);
}
share('Number of files', data('files').inodes_used, data('files').inode_limit);
for (const box of data('mailboxes')) share('Mailbox ' + box.email, box._diskused, box._diskquota);
for (const site of data('certificates')) {
    const left = Math.floor((site.certificate.not_after - Date.now() / 1000) / 86400);
    if (left < days) problems.push('The certificate of ' + site.servername + (left < 0 ? ' has ended' : ' ends in ' + left + ' days'));
}
if (refused.length === 4) {
    problems.length = 0;
    problems.push(account[refused[0]].error);
}

node.status({ fill: problems.length ? 'red' : 'green', shape: 'dot', text: problems.length ? problems.length + ' to look at' : 'all good' });
msg = { title: 'Hosting ' + env.get('CPANEL_USER'), problems: problems, figures: figures };
msg.payload = problems.length ? problems.join('\n') : 'All good';
return msg;
