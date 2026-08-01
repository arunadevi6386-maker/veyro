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

        const user = username.value.trim();
        const mail = email.value.trim();
        const pass = password.value;
        const confirm = confirmPassword.value;

        if (!user || !mail || !pass || !confirm) {

            alert("Please fill all fields.");

            return;

        }

        if (pass !== confirm) {

            alert("Passwords do not match.");

            return;

        }

        submitBtn.disabled = true;

        submitBtn.textContent = "Creating Account...";

        const formData = new FormData();

        formData.append("username", user);
        formData.append("email", mail);
        formData.append("password", pass);

        try {

            const res = await fetch("/register", {

                method: "POST",

                body: formData

            });

            const data = await res.json();

            if (data.success) {

                alert("Account created successfully!");

                window.location.href = "/login";

            }

            else {

                alert(data.error || "Registration failed.");

            }

        }

        catch (err) {

            console.error(err);

            alert("Server Error");

        }

        submitBtn.disabled = false;

        submitBtn.textContent = "Create Account";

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
// EMAIL VALIDATION
// ======================================================

if (email) {

    email.addEventListener("blur", function () {

        const value = email.value.trim();

        if (
            value !== "" &&
            !value.includes("@")
        ) {

            alert("Please enter a valid email address.");

            email.focus();

        }

    });

}

// ======================================================
// PASSWORD STRENGTH
// ======================================================

if (password) {

    password.addEventListener("blur", function () {

        if (
            password.value.length > 0 &&
            password.value.length < 6
        ) {

            alert("Password must be at least 6 characters.");

            password.focus();

        }

    });

}

// ======================================================
// DEBUG
// ======================================================

console.log("Register Page Loaded");