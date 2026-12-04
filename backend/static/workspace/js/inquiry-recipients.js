const recipients = document.querySelector("[data-inquiry-recipients]");
const updateCount = () => {
    const count = recipients.querySelectorAll("input[name=recipients]:checked").length;
    recipients.querySelector("[data-recipient-count]").textContent = `${count} selected`;
    const empty = recipients.querySelector("[data-no-recipients]");
    if (empty) empty.hidden = count > 0;
};
recipients.addEventListener("change", updateCount);
window.addEventListener("pageshow", updateCount);
