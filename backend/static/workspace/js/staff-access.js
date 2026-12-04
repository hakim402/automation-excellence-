const staffForm = document.querySelector("[data-staff-access]");
if (staffForm) {
    const active = staffForm.elements.is_active;
    const roles = [...staffForm.querySelectorAll('input[name^="roles_"]')];
    const originalInquiryRoles = staffForm.querySelectorAll('[data-original-inquiry-access] input[value="inquiry_manager"]');

    function describeChanges() {
        staffForm.querySelector("[data-inactive-impact]").hidden = active.checked;
        staffForm.querySelector("[data-no-access-impact]").hidden = !active.checked || roles.some(role => role.checked);
        const losesInquiryAccess = [...originalInquiryRoles].some(role => !active.checked || !role.checked);
        staffForm.querySelector("[data-inquiry-impact]").hidden = !losesInquiryAccess;
    }

    staffForm.addEventListener("change", describeChanges);
    window.addEventListener("pageshow", describeChanges);
    describeChanges();
}
