// JavaScript specific to the dashboard

document.addEventListener('DOMContentLoaded', () => {
    console.log('Dashboard JavaScript loaded.');
    // Functions to fetch and display data from backend services will go here

    // Example: Scroll to section when nav link is clicked
    document.querySelectorAll('.dashboard-header nav ul li a').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            document.querySelector(this.getAttribute('href')).scrollIntoView({
                behavior: 'smooth'
            });
        });
    });
});
