{
  // Carry the tag from the link someone arrived on (?utm_source=linkedin) to our own sign-up page
  const tags = [...new URLSearchParams(location.search)].filter(([k]) => /^utm_(source|medium|campaign|content)$/.test(k));
  if (tags.length) for (const a of document.querySelectorAll("a[data-join]")) {
    const u = new URL(a.href);
    for (const [k, v] of tags) u.searchParams.set(k, v);
    a.href = u;
  }
}
