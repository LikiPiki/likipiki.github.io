// GitHub's /latest/download/ needs a fixed filename. PocketDrop puts the tag in each ZIP.
async function pocketDropZip(build) {
    const response = await fetch("https://api.github.com/repos/LikiPiki/PocketDrop/releases/latest", {
        signal: AbortSignal.timeout(5000),
        referrerPolicy: "no-referrer"
    });
    if (!response.ok) return;

    const { tag_name: tag, assets } = await response.json();
    const suffix = build === "armhf" ? "-armhf.zip" : ".zip";
    const asset = assets.find(file => file.name === `PocketDrop-${tag}${suffix}` ||
        file.name === `PocketDrop${suffix}`);
    if (asset) {
        return `https://github.com/LikiPiki/PocketDrop/releases/download/${encodeURIComponent(tag)}/${encodeURIComponent(asset.name)}`;
    }
}

for (const link of document.querySelectorAll("a[data-pocketdrop]")) {
    link.addEventListener("click", async event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        if (link.ariaBusy === "true") return;
        const label = link.textContent;
        link.ariaBusy = "true";
        link.textContent = "Ищу ZIP…";
        const url = await pocketDropZip(link.dataset.pocketdrop).catch(() => null);
        link.textContent = label;
        link.ariaBusy = "false";
        location.assign(url || link.href);
    });
}
