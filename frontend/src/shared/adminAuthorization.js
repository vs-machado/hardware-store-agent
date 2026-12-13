export function adminAuthorization(username, password) {
  return `Basic ${btoa(`${username}:${password}`)}`;
}
