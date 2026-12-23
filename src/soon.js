const all = msg.payload.slice().sort((a, b) => (a.days ?? 1e9) - (b.days ?? 1e9));
const problems = all.filter(domain => domain.problem);
node.status({ fill: problems.length ? 'red' : 'green', shape: 'dot', text: problems.length ? problems.length + ' to look at' : all.length + ' domains, all good' });
return {
    title: 'Domains', domains: all, problems: problems,
    payload: problems.length ? problems.map(domain => domain.domain + ' ' + domain.problem).join('\n') : 'All good'
};
