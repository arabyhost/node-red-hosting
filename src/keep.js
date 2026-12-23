// cPanel answers 200 with status 0 when a plan does not have the feature.
const answer = msg.payload;
if (msg.statusCode === 200 && answer && answer.status === 1) {
    msg.payload = { data: answer.data };
} else if (msg.statusCode === 401 || msg.statusCode === 403) {
    msg.payload = { error: 'cPanel did not accept the username or the API token' };
} else {
    msg.payload = { error: (answer && answer.errors && answer.errors[0]) || 'no answer (' + msg.statusCode + ')' };
}
delete msg.headers;
return msg;
