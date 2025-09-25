 function sendMessage(event) {
            event.preventDefault();
            
            const formData = new FormData(event.target);
            const name = formData.get('name');
            const email = formData.get('email');
            const message = formData.get('message');
            
            let body = `Name: ${name}\n`;
            body += `Email: ${email}\n`;
            body += `\nMessage:\n${message}`;
            
            const mailtoLink = `mailto:your@brainifybooks.com?body=${encodeURIComponent(body)}`;
            window.location.href = mailtoLink;
            
            alert('Thank you for the message! Email client opens.');
            event.target.reset();
        }