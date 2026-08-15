// ======================================================
// DOM
// ======================================================

const form = document.getElementById("loginForm");

const email = document.getElementById("email");

const password = document.getElementById("password");

const togglePassword = document.getElementById("togglePassword");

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

// ======================================================
// ENTER KEY
// ======================================================

document.addEventListener("keydown", function (e) {

    if (e.key === "Enter") {

        if (form) {

            form.requestSubmit();

        }

    }

});
// ======================================================
// LOGIN
// ======================================================

if (form) {

    form.addEventListener("submit", async function (e) {

        e.preventDefault();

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

                alert(
                    data.error || "Login Failed"
                );

            }

        }

        catch (err) {

            console.error(err);

            alert("Server Error");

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

        alert(
            messages[error] ||
            "Google sign-in failed. Please try again."
        );

    }

});

// ======================================================
// BASIC VALIDATION
// ======================================================

if (email) {

    email.addEventListener("blur", function () {

        if (
            email.value.trim() !== "" &&
            !email.value.includes("@")
        ) {

            alert("Please enter a valid email.");

            email.focus();

        }

    });

}

if (password) {

    password.addEventListener("blur", function () {

        if (
            password.value !== "" &&
            password.value.length < 6
        ) {

            alert(
                "Password must be at least 6 characters."
            );

            password.focus();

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