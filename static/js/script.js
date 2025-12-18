function sendParticle() {
    const eve = document.getElementById("eve").checked;

    fetch("/send", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ eve: eve })
    })
    .then(res => res.json())
    .then(data => {
        const row = `
            <tr>
                <td>${data.mode}</td>
                <td>${data.alice_bit}</td>
                <td>${data.bob_result}</td>
                <td>${data.error ? "❌" : "✔"}</td>
            </tr>
        `;
        document.getElementById("log").innerHTML += row;
    });
}
