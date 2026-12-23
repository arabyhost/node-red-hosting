const host = env.get('CPANEL_HOST'), user = env.get('CPANEL_USER'), token = env.get('CPANEL_TOKEN');
if (!token || !user || host === 'server.example.com') {
    node.error('Double-click the tab and fill CPANEL_HOST, CPANEL_USER and CPANEL_TOKEN', msg);
    return null;
}
const questions = {
    usage: 'ResourceUsage/get_usages',
    files: 'Quota/get_quota_info',
    mailboxes: 'Email/list_pops_with_disk',
    certificates: 'SSL/installed_hosts'
};
Object.keys(questions).forEach((name, index) => node.send({
    url: 'https://' + host + ':2083/execute/' + questions[name],
    headers: { Authorization: 'cpanel ' + user + ':' + token },
    parts: { id: msg._msgid, index: index, count: 4, type: 'object', key: name }
}));
return null;
