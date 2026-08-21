// ======================================================
// DOM
// ======================================================

const form = document.getElementById("registerForm");

const username = document.getElementById("username");

const email = document.getElementById("email");

const password = document.getElementById("password");

const confirmPassword =
    document.getElementById("confirmPassword");

const togglePassword =
    document.getElementById("togglePassword");

const termsConsent = document.getElementById("termsConsent");

const registerError = document.getElementById("registerError");

const registerErrorText = document.getElementById("registerErrorText");

const closeRegisterError = document.getElementById("closeRegisterError");

let registerErrorTarget = null;

function clearRegisterError() {

    if (registerError) {
        registerError.hidden = true;
    }

    if (registerErrorTarget) {
        registerErrorTarget.removeAttribute("aria-invalid");
        registerErrorTarget = null;
    }

}

function showRegisterError(message, focusTarget = null) {

    if (registerErrorText) {
        registerErrorText.textContent = message;
    }

    if (registerError) {
        registerError.hidden = false;
    }

    if (focusTarget) {
        if (
            registerErrorTarget &&
            registerErrorTarget !== focusTarget
        ) {
            registerErrorTarget.removeAttribute("aria-invalid");
        }

        registerErrorTarget = focusTarget;
        focusTarget.setAttribute("aria-invalid", "true");
        focusTarget.focus();
    }

}

function validateEmailField(focusOnError = false) {

    if (!email) {
        return true;
    }

    const value = email.value.trim();

    if (!value || !email.validity.valid || value.length > 254) {
        showRegisterError(
            value ? "Enter a valid email address." : "Enter your email address.",
            focusOnError ? email : null
        );
        return false;
    }

    return true;

}

function validateRegisterForm() {

    const user = username ? username.value.trim() : "";
    const mail = email ? email.value.trim() : "";
    const pass = password ? password.value : "";
    const confirm = confirmPassword ? confirmPassword.value : "";

    if (!user) {
        showRegisterError("Enter a username to continue.", username);
        return null;
    }

    if (user.length > 80) {
        showRegisterError("Username is too long.", username);
        return null;
    }

    if (!validateEmailField(true)) {
        return null;
    }

    if (!pass) {
        showRegisterError("Create a password to continue.", password);
        return null;
    }

    if (pass.length < 6) {
        showRegisterError("Password must be at least 6 characters.", password);
        return null;
    }

    if (pass.length > 256) {
        showRegisterError("Password is too long.", password);
        return null;
    }

    if (!confirm) {
        showRegisterError("Confirm your password to continue.", confirmPassword);
        return null;
    }

    if (pass !== confirm) {
        showRegisterError("Passwords do not match.", confirmPassword);
        return null;
    }

    if (!termsConsent || !termsConsent.checked) {
        showRegisterError(
            "Please agree to the Terms of Service and Privacy Policy.",
            termsConsent
        );
        return null;
    }

    return { user, mail, pass };

}

// ======================================================
// SHOW / HIDE PASSWORD
// ======================================================

if (togglePassword) {

    togglePassword.addEventListener("click", function () {

        if (password.type === "password") {

            password.type = "text";

            togglePassword.innerHTML =
                '<i class="fa-regular fa-eye-slash"></i>';

        }

        else {

            password.type = "password";

            togglePassword.innerHTML =
                '<i class="fa-regular fa-eye"></i>';

        }

    });

}

// ======================================================
// AUTO FOCUS
// ======================================================

window.onload = function () {

    if (username) {

        username.focus();

    }

};
// ======================================================
// REGISTER
// ======================================================

if (form) {

    form.addEventListener("submit", async function (e) {

        e.preventDefault();

        const submitBtn = document.querySelector(".login-btn");
        const values = validateRegisterForm();

        if (!values || !submitBtn) {
            return;
        }

        submitBtn.disabled = true;

        submitBtn.textContent = "Creating Account...";

        const formData = new FormData();

        formData.append("username", values.user);
        formData.append("email", values.mail);
        formData.append("password", values.pass);
        formData.append("terms_consent", "true");

        try {

            const res = await fetch("/register", {

                method: "POST",

                body: formData

            });

            const data = await res.json();

            if (data.success) {

                window.location.href = "/login";

            }

            else {

                showRegisterError(
                    data.error || "Registration failed. Please try again."
                );

            }

        }

        catch (err) {

            console.error(err);

            showRegisterError("Server error. Please try again.");

        }

        submitBtn.disabled = false;

        submitBtn.textContent = "Create Account";

    });

}
if (closeRegisterError) {

    closeRegisterError.addEventListener("click", clearRegisterError);

}

document.addEventListener("keydown", function (event) {

    if (event.key === "Escape") {
        clearRegisterError();
    }

});

// ======================================================
// EMAIL VALIDATION
// ======================================================

if (email) {

    email.addEventListener("input", clearRegisterError);

    email.addEventListener("blur", function () {

        const value = email.value.trim();

        if (value !== "") {
            validateEmailField(false);
        }

    });

}

// ======================================================
// PASSWORD STRENGTH
// ======================================================

if (password) {

    password.addEventListener("input", clearRegisterError);

    password.addEventListener("blur", function () {

        if (
            password.value.length > 0 &&
            password.value.length < 6
        ) {

            showRegisterError(
                "Password must be at least 6 characters.",
                password
            );

        }

    });

}

if (username) {
    username.addEventListener("input", clearRegisterError);
}

if (confirmPassword) {

    confirmPassword.addEventListener("input", clearRegisterError);

    confirmPassword.addEventListener("blur", function () {
        if (
            confirmPassword.value !== "" &&
            password &&
            password.value !== confirmPassword.value
        ) {
            showRegisterError("Passwords do not match.", confirmPassword);
        }
    });

}

if (termsConsent) {
    termsConsent.addEventListener("change", clearRegisterError);
}

// ======================================================
// DEBUG
// ======================================================

console.log("Register Page Loaded");
