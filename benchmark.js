const ITERATIONS = 1000000;
const DATA_SIZE = 50;

// Generate dummy data
const data = [];
for (let i = 0; i < DATA_SIZE; i++) {
    data.push([`id_${i}`, `name_${i}`, `email_${i}`, `phone_${i}`, `city_${i}`]);
}

function runOriginal() {
    let out = "";
    let index = 0;
    for (let i = 0; i < data.length; i++) {
        index++;
        out += `
                <tr>
                    <td class="text-light"> ${index} </td>
                    <td class="text-light"> ${data[i][1]} </td>
                    <td class="text-light"> ${data[i][2]} </td>
                    <td class="text-light"> ${data[i][3]} </td>
                    <td class="text-light"> ${data[i][4]} </td>
                    <td class="text-light"> <button id="${data[i][0]}" onClick="ContactDeleteID(this.id)" class="btn btn-sm btn-glow-red">Delete</button></td>

                </tr>
        `;
    }
    return out;
}

function runArrayJoin() {
    let out = [];
    for (let i = 0; i < data.length; i++) {
        out.push(`
                <tr>
                    <td class="text-light"> ${i + 1} </td>
                    <td class="text-light"> ${data[i][1]} </td>
                    <td class="text-light"> ${data[i][2]} </td>
                    <td class="text-light"> ${data[i][3]} </td>
                    <td class="text-light"> ${data[i][4]} </td>
                    <td class="text-light"> <button id="${data[i][0]}" onClick="ContactDeleteID(this.id)" class="btn btn-sm btn-glow-red">Delete</button></td>

                </tr>
        `);
    }
    return out.join('');
}

// Warmup
for (let i = 0; i < 1000; i++) {
    runOriginal();
    runArrayJoin();
}

const originalStart = performance.now();
for (let i = 0; i < ITERATIONS; i++) {
    runOriginal();
}
const originalTime = performance.now() - originalStart;

const optimizedStart = performance.now();
for (let i = 0; i < ITERATIONS; i++) {
    runArrayJoin();
}
const optimizedTime = performance.now() - optimizedStart;

console.log(`Original Time: ${originalTime.toFixed(2)} ms`);
console.log(`Array Join Time: ${optimizedTime.toFixed(2)} ms`);
console.log(`Speedup: ${(originalTime / optimizedTime).toFixed(2)}x`);
