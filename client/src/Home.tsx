import React, { useState } from 'react'

function Home() {
    const [file, setFile] = useState<File | null>(null)
    const [question, setQuestion] = useState('')
    const [error, setError] = useState('')

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files) {
          setFile(e.target.files[0]);
        }
      };

    const sendPdf = (e: React.FormEvent<HTMLFormElement>) => {
        e.preventDefault()
        if(!file){
            setError('you have to upload your file')
        }else{
            // FormData Automatically handles "multipart/form-data" content type and boundaries
            // But not for Axios, for Axios we should tell that headers has Content-Type: multipart/form-data
            const formData = new FormData()
            formData.append("file", file)
            fetch("http://127.0.0.1:5000/uploadPdf", {
                method: "POST",
                body: formData
            }).then((res) => res.json())
            .then((result) => console.log(result))
        }
    }

    const sendQuestion = (e: React.KeyboardEvent<HTMLInputElement>) => {
        if(e.key === "Enter") console.log('you clicked on Enter')
    }

  return (
    <div>
        {error? error: null}
        <form onSubmit={sendPdf}>
            <label>Select a file:</label>
            <input type="file" id="myfile" name="myfile" accept='.pdf' onChange={handleFileChange}/>
            <button>Send</button>
        </form>
        <input type="text" name='text' placeholder='Ask you Question' style={{width: 400}} onChange={(e) => setQuestion(e.target.value)} onKeyDown={sendQuestion} />
    </div>
  )
}

export default Home