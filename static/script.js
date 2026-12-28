
// TaskFlow JavaScript

document.addEventListener("DOMContentLoaded", function () {

    // Confirm before deleting a task
    const deleteButtons = document.querySelectorAll(".delete");

    deleteButtons.forEach(function (button) {
        button.addEventListener("click", function (event) {
            const confirmDelete = confirm("Are you sure you want to delete this task?");

            if (!confirmDelete) {
                event.preventDefault();
            }
        });
    });

    // Welcome message in console
    console.log("Welcome to TaskFlow!");
});
