// ======================================================
// DOM
// ======================================================

const form = document.getElementById("loginForm");

const email = document.getElementById("email");

const password = document.getElementById("password");

const togglePassword = document.getElementById("togglePassword");

const loginError = document.getElementById("loginError");

const loginErrorText = document.getElementById("loginErrorText");

const closeLoginError = document.getElementById("closeLoginError");

let loginErrorTarget = null;

function clearLoginError() {

    if (loginError) {
        loginError.hidden = true;
    }

    if (loginErrorTarget) {
        loginErrorTarget.removeAttribute("aria-invalid");
        loginErrorTarget = null;
    }

}

function showLoginError(message, focusTarget = null) {

    if (loginErrorText) {
        loginErrorText.textContent = message;
    }

    if (loginError) {
        loginError.hidden = false;
    }

    if (focusTarget) {
        if (loginErrorTarget && loginErrorTarget !== focusTarget) {
            loginErrorTarget.removeAttribute("aria-invalid");
        }

        loginErrorTarget = focusTarget;
        focusTarget.setAttribute("aria-invalid", "true");
        focusTarget.focus();
    }

}

function validateEmailField(focusOnError = false) {

    if (!email) {
        return true;
    }

    const value = email.value.trim();

    if (!value) {
        showLoginError(
            "Enter your email address to continue.",
            focusOnError ? email : null
        );
        return false;
    }

    if (!email.validity.valid) {
        showLoginError(
            "Enter a valid email address.",
            focusOnError ? email : null
        );
        return false;
    }

    return true;

}

// ======================================================
// PASSWORD SHOW / HIDE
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

if (closeLoginError) {

    closeLoginError.addEventListener("click", clearLoginError);

}

document.addEventListener("keydown", function (event) {

    if (event.key === "Escape") {
        clearLoginError();
    }

});
// ======================================================
// LOGIN
// ======================================================

if (form) {

    form.addEventListener("submit", async function (e) {

        e.preventDefault();

        if (!validateEmailField(true)) {
            return;
        }

        if (!password || !password.value) {
            showLoginError("Enter your password to continue.", password);
            return;
        }

        if (password.value.length < 6) {
            showLoginError(
                "Password must be at least 6 characters.",
                password
            );
            return;
        }

        const submitBtn = document.querySelector(".login-btn");

        submitBtn.disabled = true;
        submitBtn.textContent = "Signing In...";

        const formData = new FormData();

        formData.append(
            "email",
            email.value.trim()
        );

        formData.append(
            "password",
            password.value
        );

        try {

            const res = await fetch("/login", {

                method: "POST",

                body: formData

            });

            const data = await res.json();

            if (data.success) {

                window.location.href =
                    data.redirect || "/";

            }

            else {

                showLoginError(data.error || "Login failed. Please try again.");

            }

        }

        catch (err) {

            console.error(err);

            showLoginError("Server error. Please try again.");

        }

        submitBtn.disabled = false;

        submitBtn.textContent = "Login";

    });

}
// ======================================================
// AUTO FOCUS
// ======================================================

window.addEventListener("load", function () {

    if (email) {

        email.focus();

    }

    const params = new URLSearchParams(window.location.search);
    const error = params.get("error");

    if (error) {

        const messages = {
            google_unavailable:
                "Google sign-in is not available right now.",
            google_cancelled:
                "Google sign-in was cancelled.",
            google_failed:
                "Google sign-in failed. Please try again.",
            google_email:
                "Google did not provide a verified email address.",
            google_account:
                "This email is already linked to a different Google account."
        };

        showLoginError(
            messages[error] ||
            "Google sign-in failed. Please try again."
        );

    }

});

// ======================================================
// BASIC VALIDATION
// ======================================================

if (email) {

    email.addEventListener("input", clearLoginError);

    email.addEventListener("blur", function () {
        if (email.value.trim() !== "") {
            validateEmailField(false);
        }
    });

}

if (password) {

    password.addEventListener("blur", function () {

        if (
            password.value !== "" &&
            password.value.length < 6
        ) {

            showLoginError(
                "Password must be at least 6 characters.",
                password
            );

        }

    });

}

// ======================================================
// GOOGLE LOGIN (Placeholder)
// ======================================================

const googleBtn = document.querySelector(".google-btn");

if (googleBtn) {

    googleBtn.addEventListener("click", function () {

        window.location.href = "/auth/google";

    });

}

// ======================================================
// DEBUG
// ======================================================

console.log("Login Page Loaded");
