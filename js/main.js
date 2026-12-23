{
  // The menu's bottom edge burns down as you read
  const root = document.documentElement;
  const burn = () => root.style.setProperty("--read", Math.min(1, scrollY / Math.max(1, root.scrollHeight - innerHeight)));
  addEventListener("scroll", burn, { passive: true });
  addEventListener("resize", burn);
  burn();

  const share = document.querySelector(".share");
  if (share && navigator.clipboard) {
    share.hidden = false;
    share.addEventListener("click", async () => {
      const label = share.textContent;
      try { await navigator.clipboard.writeText(location.href.split("#")[0]); share.textContent = "Link copied"; }
      catch { share.textContent = "Couldn’t copy. Use the address bar"; }
      setTimeout(() => (share.textContent = label), 2500);
    });
  }
}
