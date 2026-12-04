const previousNotificationsLink = document.querySelector('[data-account-section="notifications"]');
if (location.hash === "#account-notifications" && previousNotificationsLink &&
    !new URLSearchParams(location.search).has("section")) {
    location.replace(previousNotificationsLink.href);
}

const profilePhoto = document.querySelector("[data-profile-photo]");
if (profilePhoto) {
    const file = profilePhoto.querySelector("[data-photo-file]");
    const image = profilePhoto.querySelector("[data-photo-image]");
    const initials = profilePhoto.querySelector("[data-photo-initials]");
    const clear = profilePhoto.querySelector("[data-photo-clear]");
    const remove = profilePhoto.querySelector("[data-photo-remove]");
    const undo = profilePhoto.querySelector("[data-photo-undo]");
    const note = profilePhoto.querySelector("[data-photo-note]");
    const existing = image.getAttribute("src");
    let previewURL;

    function updatePhoto() {
        const selected = file.files[0];
        const removed = clear?.checked;
        const current = selected ? previewURL : (removed ? null : existing);
        if (current) image.src = current;
        else image.removeAttribute("src");
        image.hidden = !current;
        initials.hidden = Boolean(current);
        remove.hidden = !existing || Boolean(selected || removed);
        undo.hidden = !selected && !removed;
        note.textContent = selected ? note.dataset.replace : (removed ? note.dataset.remove : "");
        note.hidden = !note.textContent;
    }

    function releasePreview() {
        if (previewURL) URL.revokeObjectURL(previewURL);
        previewURL = undefined;
    }

    file.addEventListener("change", () => {
        releasePreview();
        if (file.files[0]) {
            previewURL = URL.createObjectURL(file.files[0]);
            if (clear) clear.checked = false;
        }
        updatePhoto();
    });

    image.addEventListener("error", () => {
        image.hidden = true;
        initials.hidden = false;
    });

    if (clear) {
        profilePhoto.querySelector("[data-photo-clear-fallback]").hidden = true;
        remove.addEventListener("click", () => {
            clear.checked = true;
            updatePhoto();
            undo.focus();
        });
    }

    undo.addEventListener("click", () => {
        file.value = "";
        if (clear) clear.checked = false;
        releasePreview();
        updatePhoto();
        file.focus();
    });

    updatePhoto();
}
