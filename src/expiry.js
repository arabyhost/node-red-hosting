let answer = msg.payload;
if (typeof answer === 'string') {
    try { answer = JSON.parse(answer); } catch (error) { answer = null; }
}
const found = { domain: msg.domain };

if (msg.statusCode === 404) {
    found.problem = 'not registered, or its extension does not publish this data';
} else if (msg.statusCode !== 200 || !answer || !Array.isArray(answer.events)) {
    found.problem = 'no answer (' + msg.statusCode + ')';
} else {
    const end = answer.events.find(event => event.eventAction === 'expiration');
    const registrar = (answer.entities || []).find(entity => (entity.roles || []).includes('registrar'));
    const name = registrar && registrar.vcardArray && registrar.vcardArray[1].find(line => line[0] === 'fn');
    found.registrar = name ? name[3] : null;
    found.status = answer.status || [];
    if (end) {
        found.ends = end.eventDate.slice(0, 10);
        found.days = Math.floor((new Date(end.eventDate) - Date.now()) / 86400000);
        if (found.days < 0) {
            found.problem = 'ended ' + -found.days + ' days ago';
        } else if (found.days <= (Number(env.get('DAYS')) || 30)) {
            found.problem = 'ends in ' + found.days + ' days';
        }
    } else {
        found.problem = 'the registry does not say when it ends';
    }
    const held = found.status.find(status => /hold|redemption|pending delete/i.test(status));
    if (held) found.problem = (found.problem ? found.problem + ', ' : '') + 'status: ' + held;
}
msg.payload = found;
delete msg.headers;
return msg;
