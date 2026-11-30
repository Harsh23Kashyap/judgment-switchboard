export function revealSection(target) {
  if (!target) return;
  const chain = [];
  for (let node = target; node; node = node.parentElement)
    if (node.tagName === "DETAILS") chain.push(node);
  chain.reverse().forEach((node) => (node.open = true));
}
function followHash() {
  const id = decodeURIComponent(location.hash.slice(1));
  const target = document.getElementById(id);
  if (target) revealSection(target);
  if (new URLSearchParams(location.search).has("case"))
    revealSection(document.getElementById("lab"));
}
document.addEventListener("click", (event) => {
  const link = event.target.closest('a[href^="#"]');
  if (!link) return;
  const target = document.getElementById(link.hash.slice(1));
  if (target) revealSection(target);
});
window.addEventListener("hashchange", followHash);
document.addEventListener("ui-content-restored", followHash);
followHash();
